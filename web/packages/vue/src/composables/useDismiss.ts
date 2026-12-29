import { onBeforeUnmount, watch, type Ref } from "vue";

export function useDismiss(
  active: Ref<boolean>,
  elements: () => Array<HTMLElement | null | undefined>,
  onDismiss: () => void,
) {
  const onPointerDown = (e: Event) => {
    const target = e.target as Node | null;
    if (!target) return;
    for (const el of elements()) {
      if (el && el.contains(target)) return;
    }
    onDismiss();
  };

  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Escape") {
      e.stopPropagation();
      onDismiss();
    }
  };

  watch(
    active,
    (open) => {
      if (typeof document === "undefined") return;
      if (open) {
        document.addEventListener("pointerdown", onPointerDown, true);
        document.addEventListener("keydown", onKeyDown, true);
      } else {
        document.removeEventListener("pointerdown", onPointerDown, true);
        document.removeEventListener("keydown", onKeyDown, true);
      }
    },
    { immediate: true },
  );

  onBeforeUnmount(() => {
    if (typeof document !== "undefined") {
      document.removeEventListener("pointerdown", onPointerDown, true);
      document.removeEventListener("keydown", onKeyDown, true);
    }
  });
}
