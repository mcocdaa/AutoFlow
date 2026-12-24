import type { Directive } from 'vue'
import { isImeComposing } from '../utils/ime'

interface TooltipBindingState {
  text: string
  cleanup: () => void
}

const bindingState = new WeakMap<HTMLElement, TooltipBindingState>()

let tooltipEl: HTMLDivElement | null = null
let activeAnchor: HTMLElement | null = null
let globalListenersAttached = false

function ensureTooltipEl(): HTMLDivElement {
  if (!tooltipEl) {
    const el = document.createElement('div')
    el.className = 'af-popover-tooltip'
    el.setAttribute('popover', 'manual')
    el.setAttribute('role', 'tooltip')
    document.body.appendChild(el)
    tooltipEl = el
  }
  if (!globalListenersAttached) {
    globalListenersAttached = true
    window.addEventListener(
      'keydown',
      (event: KeyboardEvent) => {
        if (!activeAnchor || event.key !== 'Escape' || isImeComposing(event)) {
          return
        }
        hideTooltip()
        event.preventDefault()
        event.stopPropagation()
      },
      true,
    )
    window.addEventListener('scroll', hideTooltip, true)
    window.addEventListener('resize', hideTooltip)
  }
  return tooltipEl
}

function positionTooltip(anchor: HTMLElement, tip: HTMLDivElement): void {
  const anchorRect = anchor.getBoundingClientRect()
  const tipRect = tip.getBoundingClientRect()
  const margin = 8

  let top = anchorRect.top - tipRect.height - margin
  if (top < margin) {
    top = anchorRect.bottom + margin
  }
  if (top + tipRect.height > window.innerHeight - margin) {
    top = Math.max(margin, window.innerHeight - tipRect.height - margin)
  }

  let left = anchorRect.left + (anchorRect.width - tipRect.width) / 2
  left = Math.max(margin, Math.min(left, window.innerWidth - tipRect.width - margin))

  tip.style.top = `${Math.round(top)}px`
  tip.style.left = `${Math.round(left)}px`
}

function showTooltip(anchor: HTMLElement): void {
  const state = bindingState.get(anchor)
  const text = state?.text.trim()
  if (!text) return

  const tip = ensureTooltipEl()
  tip.textContent = text
  activeAnchor = anchor

  try {
    if (typeof tip.showPopover === 'function') {
      if (!tip.matches(':popover-open')) {
        tip.showPopover()
      }
    } else {
      tip.dataset.open = 'true'
    }
  } catch {
    tip.dataset.open = 'true'
  }

  positionTooltip(anchor, tip)
}

export function hideTooltip(): void {
  if (!tooltipEl || !activeAnchor) return
  activeAnchor = null
  try {
    if (typeof tooltipEl.hidePopover === 'function') {
      if (tooltipEl.matches(':popover-open')) {
        tooltipEl.hidePopover()
      }
    }
  } catch {
    // ignore environments without popover support
  }
  delete tooltipEl.dataset.open
}

function normalizeText(value: unknown): string {
  return typeof value === 'string' ? value.trim() : ''
}

export const vTooltip: Directive<HTMLElement, string | undefined | null> = {
  mounted(el, binding) {
    const onShow = () => showTooltip(el)
    const onHide = () => {
      if (activeAnchor === el) hideTooltip()
    }

    el.addEventListener('mouseenter', onShow)
    el.addEventListener('focusin', onShow)
    el.addEventListener('mouseleave', onHide)
    el.addEventListener('focusout', onHide)
    el.addEventListener('pointerdown', onHide)

    bindingState.set(el, {
      text: normalizeText(binding.value),
      cleanup: () => {
        el.removeEventListener('mouseenter', onShow)
        el.removeEventListener('focusin', onShow)
        el.removeEventListener('mouseleave', onHide)
        el.removeEventListener('focusout', onHide)
        el.removeEventListener('pointerdown', onHide)
      },
    })
  },
  updated(el, binding) {
    const state = bindingState.get(el)
    if (!state) return
    const nextText = normalizeText(binding.value)
    state.text = nextText
    if (activeAnchor === el && tooltipEl) {
      if (!nextText) {
        hideTooltip()
      } else {
        tooltipEl.textContent = nextText
        positionTooltip(el, tooltipEl)
      }
    }
  },
  beforeUnmount(el) {
    if (activeAnchor === el) {
      hideTooltip()
    }
    const state = bindingState.get(el)
    state?.cleanup()
    bindingState.delete(el)
  },
}
