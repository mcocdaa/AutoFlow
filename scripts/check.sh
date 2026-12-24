#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"
echo "==> [AutoFlow] Docs architecture guard..."
python3 scripts/check_docs_architecture.py
echo "==> [AutoFlow] Backend ruff check..."
uv run --frozen ruff check backend/app backend/tests plugins
echo "==> [AutoFlow] Backend ruff format check..."
uv run --frozen ruff format --check backend/app backend/tests plugins
echo "==> [AutoFlow] Backend pytest..."
uv run --frozen pytest -q

cd "$PROJECT_ROOT/frontend"
echo "==> [AutoFlow] Frontend lint..."
npm run lint
echo "==> [AutoFlow] Frontend build..."
npm run build:web

echo "✓ 全部检查通过 (AutoFlow)"
