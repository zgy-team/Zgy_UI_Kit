import { onBeforeUnmount, watch, type Ref } from "vue";

interface DismissEntry {
  id: number;
  elements: () => Array<HTMLElement | null | undefined>;
  onDismiss: () => void;
}

let nextDismissId = 1;
const overlayStack: DismissEntry[] = [];
let listenersBound = false;

function handlePointerDown(e: Event) {
  const target = e.target as Node | null;
  if (!target || overlayStack.length === 0) return;

  // Find the topmost overlay containing the click target; dismiss only overlays above it.
  let hitIndex = -1;
  for (let i = overlayStack.length - 1; i >= 0; i -= 1) {
    const entry = overlayStack[i];
    if (entry.elements().some((el) => el && el.contains(target))) {
      hitIndex = i;
      break;
    }
  }
  const toDismiss = overlayStack.slice(hitIndex + 1).reverse();
  for (const entry of toDismiss) {
    entry.onDismiss();
  }
}

function handleKeyDown(e: KeyboardEvent) {
  if (e.key !== "Escape" || e.defaultPrevented || overlayStack.length === 0) return;
  const top = overlayStack[overlayStack.length - 1];
  e.preventDefault();
  top.onDismiss();
}

function bindDocumentListeners() {
  if (listenersBound || typeof document === "undefined") return;
  document.addEventListener("pointerdown", handlePointerDown, true);
  // Bubble phase lets inner handlers (submenu Escape, search clear, etc.) run first and preventDefault().
  document.addEventListener("keydown", handleKeyDown, false);
  listenersBound = true;
}

function unbindIfEmpty() {
  if (!listenersBound || overlayStack.length > 0 || typeof document === "undefined") return;
  document.removeEventListener("pointerdown", handlePointerDown, true);
  document.removeEventListener("keydown", handleKeyDown, false);
  listenersBound = false;
}

/** Reports whether any child dismissible overlay currently sits on the global stack. */
export function hasActiveOverlay(): boolean {
  return overlayStack.length > 0;
}

export function useDismiss(
  active: Ref<boolean>,
  elements: () => Array<HTMLElement | null | undefined>,
  onDismiss: () => void,
) {
  const entry: DismissEntry = {
    id: nextDismissId++,
    elements,
    onDismiss,
  };

  const push = () => {
    if (overlayStack.some((item) => item.id === entry.id)) return;
    overlayStack.push(entry);
    bindDocumentListeners();
  };

  const remove = () => {
    const idx = overlayStack.findIndex((item) => item.id === entry.id);
    if (idx !== -1) {
      overlayStack.splice(idx, 1);
      unbindIfEmpty();
    }
  };

  watch(
    active,
    (open) => {
      if (typeof document === "undefined") return;
      if (open) push();
      else remove();
    },
    { immediate: true },
  );

  onBeforeUnmount(remove);
}
