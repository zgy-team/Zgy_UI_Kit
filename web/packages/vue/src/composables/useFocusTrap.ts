import { onBeforeUnmount, watch, type Ref } from "vue";

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not(:disabled)",
  "input:not(:disabled):not([type='hidden'])",
  "select:not(:disabled)",
  "textarea:not(:disabled)",
  "[tabindex]:not([tabindex='-1'])",
].join(", ");

const activeTraps: symbol[] = [];

function pushTrap(id: symbol) {
  const idx = activeTraps.indexOf(id);
  if (idx >= 0) activeTraps.splice(idx, 1);
  activeTraps.push(id);
}

function popTrap(id: symbol) {
  const idx = activeTraps.indexOf(id);
  if (idx >= 0) activeTraps.splice(idx, 1);
}

function isTopTrap(id: symbol): boolean {
  return activeTraps.length > 0 && activeTraps[activeTraps.length - 1] === id;
}

function isFocusableVisible(el: HTMLElement): boolean {
  if (el.hasAttribute("disabled") || el.hasAttribute("inert")) return false;
  if (el.closest("[inert], [aria-hidden='true']")) return false;
  const style = typeof getComputedStyle === "function" ? getComputedStyle(el) : null;
  if (style && (style.display === "none" || style.visibility === "hidden")) return false;
  return true;
}

export function useFocusTrap(containerRef: Ref<HTMLElement | null>, active: Ref<boolean>) {
  const trapId = Symbol("zgy-focus-trap");
  let previousFocus: HTMLElement | null = null;

  const getFocusable = (root: HTMLElement) =>
    Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(isFocusableVisible);

  const restoreFocus = () => {
    const prev = previousFocus;
    previousFocus = null;
    if (prev && prev.isConnected) {
      prev.focus?.();
    }
  };

  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key !== "Tab" || !containerRef.value || !isTopTrap(trapId)) return;
    const current = document.activeElement as HTMLElement | null;
    // Allow Tab inside teleported child popups (ZSelect/ZMenu/ZPopover) opened from inside the dialog.
    if (current && current.closest("[data-zgy-portal]") && !current.closest(".zgy-dialog-backdrop, .zgy-drawer-backdrop")) {
      return;
    }
    const focusables = getFocusable(containerRef.value);
    if (focusables.length === 0) {
      e.preventDefault();
      containerRef.value.focus();
      return;
    }
    const first = focusables[0];
    const last = focusables[focusables.length - 1];

    if (e.shiftKey) {
      if (!current || current === first || !containerRef.value.contains(current)) {
        e.preventDefault();
        last.focus();
      }
    } else if (!current || current === last || !containerRef.value.contains(current)) {
      e.preventDefault();
      first.focus();
    }
  };

  watch(
    active,
    (isOpen) => {
      if (typeof document === "undefined") return;
      if (isOpen) {
        previousFocus = document.activeElement as HTMLElement | null;
        pushTrap(trapId);
        document.addEventListener("keydown", onKeyDown, true);
        queueMicrotask(() => {
          const root = containerRef.value;
          if (!active.value || !root || !isTopTrap(trapId)) return;
          const focusables = getFocusable(root);
          (focusables[0] ?? root).focus?.();
        });
      } else {
        const wasTop = isTopTrap(trapId);
        popTrap(trapId);
        document.removeEventListener("keydown", onKeyDown, true);
        if (wasTop) restoreFocus();
        else previousFocus = null;
      }
    },
    { immediate: true },
  );

  onBeforeUnmount(() => {
    const wasTop = isTopTrap(trapId);
    popTrap(trapId);
    if (typeof document !== "undefined") {
      document.removeEventListener("keydown", onKeyDown, true);
    }
    if (wasTop) restoreFocus();
    else previousFocus = null;
  });
}
