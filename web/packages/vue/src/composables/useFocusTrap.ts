import { onBeforeUnmount, watch, type Ref } from "vue";

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not(:disabled)",
  "input:not(:disabled):not([type='hidden'])",
  "select:not(:disabled)",
  "textarea:not(:disabled)",
  "[tabindex]:not([tabindex='-1'])",
].join(", ");

export function useFocusTrap(containerRef: Ref<HTMLElement | null>, active: Ref<boolean>) {
  let previousFocus: HTMLElement | null = null;

  const getFocusable = (root: HTMLElement) =>
    Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
      (el) => !el.hasAttribute("disabled") && el.getAttribute("aria-hidden") !== "true",
    );

  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key !== "Tab" || !containerRef.value) return;
    const focusables = getFocusable(containerRef.value);
    if (focusables.length === 0) {
      e.preventDefault();
      containerRef.value.focus();
      return;
    }
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    const current = document.activeElement as HTMLElement | null;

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
        document.addEventListener("keydown", onKeyDown, true);
        queueMicrotask(() => {
          const root = containerRef.value;
          if (!root) return;
          const focusables = getFocusable(root);
          (focusables[0] ?? root).focus?.();
        });
      } else {
        document.removeEventListener("keydown", onKeyDown, true);
        previousFocus?.focus?.();
        previousFocus = null;
      }
    },
    { immediate: true },
  );

  onBeforeUnmount(() => {
    if (typeof document !== "undefined") {
      document.removeEventListener("keydown", onKeyDown, true);
    }
  });
}
