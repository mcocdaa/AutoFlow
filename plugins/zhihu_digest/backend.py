# @file /plugins/zhihu_digest/backend.py
# @brief 知乎回答总结插件后端实现
# @create 2026-03-15 00:00:00
# @update 2026-08-10 迁移为 Plugin 基类新 ABI(工具函数收敛至 plugins.common.helpers)
# @update 2026-08-11 迁移为类方法形态,cookie 解析收敛为 self.setting

from __future__ import annotations

import re
import time
from typing import Any

from app.core.plugin import CatalogEntry, Plugin
from app.core.registry import ActionContext

from plugins.common.helpers import is_truthy, read_text, utc_now_iso, write_text


def _parse_answer_url(url: str) -> tuple[str | None, str | None]:
    m = re.search(r"/question/(\d+)/answer/(\d+)", url)
    if not m:
        return None, None
    return m.group(1), m.group(2)


class ZhihuDigestPlugin(Plugin):
    """知乎回答总结插件"""

    name = "zhihu-digest"
    version = "0.1.0"
    description = "知乎回答抓取与摘要草稿"
    description_en = "Q&A answer scraping and Markdown draft publishing"
    dry_run_env = "AUTOFLOW_ZHIHU_DRY_RUN"
    actions = {
        "zhihu.fetch_answer": "_fetch_answer",
        "zhihu.post_answer_draft": "_post_answer_draft",
    }
    action_catalog = {
        "zhihu.fetch_answer": CatalogEntry(
            label="知乎回答采集",
            label_en="Fetch Answer",
            desc="拉取知乎指定问题回答正文内容",
            desc_en="Fetch Q&A article body from target URL",
            icon="read",
            category="scraper",
            default_params={
                "url": "https://www.zhihu.com/question/123456/answer/789012",
                "dry_run": True,
            },
        ),
        "zhihu.post_answer_draft": CatalogEntry(
            label="知乎草稿投递",
            label_en="Post Answer Draft",
            desc="将 Markdown 内容自动投递至知乎草稿",
            desc_en="Publish Markdown summary to draft box",
            icon="edit",
            category="scraper",
            default_params={
                "question_url": "https://www.zhihu.com/question/123456",
                "content_md": "{{input}}",
                "dry_run": True,
            },
        ),
    }

    def _fetch_answer(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        url = str(params.get("url", "")).strip()
        if not url:
            raise ValueError("url is required")

        question_id, answer_id = _parse_answer_url(url)
        if question_id is None or answer_id is None:
            raise ValueError("unsupported zhihu answer url")

        if self.is_dry_run(ctx, params):
            answer_text = '点赞后弹出来的"已赞同"可以上下拖动。'
            rel = write_text(ctx, f"zhihu/answers/{answer_id}.txt", answer_text)
            return {
                "question_id": question_id,
                "answer_id": answer_id,
                "question_title": None,
                "answer_text_path": rel,
                "source_url": url,
                "fetched_at": utc_now_iso(),
                "dry_run": True,
            }

        mode = str(params.get("mode", "auto")).lower()
        timeout_seconds = float(params.get("timeout_seconds", 30))
        cookie = self.setting(params, "cookie", env_var="ZHIHU_COOKIE")
        headless = is_truthy(params.get("headless", True))

        if mode in {"auto", "playwright"}:
            return self._fetch_answer_playwright(
                ctx=ctx,
                url=url,
                question_id=question_id,
                answer_id=answer_id,
                timeout_seconds=timeout_seconds,
                cookie=cookie,
                headless=headless,
            )
        raise ValueError(f"unsupported mode: {mode}")

    def _fetch_answer_playwright(
        self,
        *,
        ctx: ActionContext,
        url: str,
        question_id: str,
        answer_id: str,
        timeout_seconds: float,
        cookie: str | None,
        headless: bool = True,
    ) -> Any:
        # 优先用 answer_id 定位目标回答的选择器,失败时回退到通用选择器
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            raise RuntimeError(f"playwright unavailable: {e}") from e

        t0 = time.time()
        p = None
        browser = None
        context = None
        try:
            p = sync_playwright().__enter__()
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            if cookie:
                context.set_extra_http_headers({"Cookie": cookie})
            page = context.new_page()
            page.goto(
                url, wait_until="domcontentloaded", timeout=int(timeout_seconds * 1000)
            )

            selectors = [
                f'div[data-aid="{answer_id}"] div.RichContent-inner',
                f'div[data-aid="{answer_id}"] div.RichContent',
                "div.RichContent-inner",
                "div.RichContent",
                "article",
            ]
            text = ""
            for sel in selectors:
                try:
                    loc = page.locator(sel).first
                    loc.wait_for(timeout=int(timeout_seconds * 1000))
                    text = loc.inner_text().strip()
                    if text:
                        break
                except Exception:
                    continue

            title = None
            try:
                title = (
                    page.locator("h1.QuestionHeader-title").first.inner_text().strip()
                )
            except Exception:
                title = None
        finally:
            if context is not None:
                try:
                    context.close()
                except Exception:
                    pass
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass
            if p is not None:
                try:
                    p.stop()
                except Exception:
                    pass

        if not text:
            raise RuntimeError("failed to extract answer text")

        rel = write_text(ctx, f"zhihu/answers/{answer_id}.txt", text)
        return {
            "question_id": question_id,
            "answer_id": answer_id,
            "question_title": title,
            "answer_text_path": rel,
            "source_url": url,
            "fetched_at": utc_now_iso(),
            "duration_ms": int((time.time() - t0) * 1000),
            "dry_run": False,
        }

    def _post_answer_draft(self, ctx: ActionContext, params: dict[str, Any]) -> Any:
        content_md = params.get("content_md")
        if content_md is None:
            raw_input = params.get("input", None)
            if raw_input is None:
                raw_input = ctx.input
            if isinstance(raw_input, dict) and "summary_path" in raw_input:
                content_md = read_text(ctx, str(raw_input["summary_path"]))
            elif isinstance(raw_input, str):
                content_md = raw_input
            else:
                content_md = ""

        content_md = str(content_md)
        if not content_md.strip():
            raise ValueError("content_md is empty")

        question_url = str(params.get("question_url", "")).strip()
        if not question_url:
            question_url = str(params.get("url", "")).strip()
        if not question_url:
            raise ValueError("question_url is required")

        rel = write_text(ctx, "zhihu/post_content.md", content_md)

        if self.is_dry_run(ctx, params):
            return {"attempted": False, "saved_path": rel, "dry_run": True}

        cookie = self.setting(params, "cookie", env_var="ZHIHU_COOKIE")
        if not cookie:
            return {
                "attempted": False,
                "saved_path": rel,
                "dry_run": False,
                "error": "missing ZHIHU_COOKIE",
            }

        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            return {
                "attempted": False,
                "saved_path": rel,
                "dry_run": False,
                "error": f"playwright unavailable: {e}",
            }

        timeout_seconds = float(params.get("timeout_seconds", 60.0))
        headless = is_truthy(params.get("headless", True))
        attempted = False
        error: str | None = None
        p = None
        browser = None
        context = None
        try:
            p = sync_playwright().__enter__()
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context()
            context.set_extra_http_headers({"Cookie": cookie})
            page = context.new_page()
            page.goto(
                question_url,
                wait_until="domcontentloaded",
                timeout=int(timeout_seconds * 1000),
            )
            attempted = True
            try:
                page.keyboard.insert_text(content_md[:5000])
            except Exception:
                pass
        except Exception as e:
            error = str(e)
        finally:
            if context is not None:
                try:
                    context.close()
                except Exception:
                    pass
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass
            if p is not None:
                try:
                    p.stop()
                except Exception:
                    pass

        return {
            "attempted": attempted,
            "saved_path": rel,
            "dry_run": False,
            "error": error,
        }


PLUGIN = ZhihuDigestPlugin
