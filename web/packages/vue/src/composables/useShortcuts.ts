import { onBeforeUnmount, onMounted } from "vue";

export interface ZShortcutBinding {
  combo: string;
  handler: (event: KeyboardEvent) => void;
  allowInInputs?: boolean;
  preventDefault?: boolean;
  enabled?: () => boolean;
}

const isEditableTarget = (target: EventTarget | null): boolean => {
  if (!target || !(target instanceof HTMLElement)) return false;
  const tag = target.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return true;
  if (target.isContentEditable) return true;
  return Boolean(target.closest?.("[contenteditable=''], [contenteditable='true']"));
};

export function matchesShortcut(event: KeyboardEvent, combo: string): boolean {
  const normalizedCombo = combo.toLowerCase().trim();
  const hasTrailingPlus = normalizedCombo === "+" || normalizedCombo.endsWith("++");
  const rawParts = (hasTrailingPlus ? normalizedCombo.slice(0, -1) : normalizedCombo)
    .split("+")
    .map((p) => p.trim())
    .filter(Boolean);
  if (hasTrailingPlus) rawParts.push("+");
  if (rawParts.length === 0) return false;

  let wantMod = false;
  let wantCtrl = false;
  let wantMeta = false;
  let wantAlt = false;
  let wantShift = false;
  let wantKey = "";

  for (const part of rawParts) {
    if (part === "mod" || part === "cmdorctrl") wantMod = true;
    else if (part === "ctrl" || part === "control") wantCtrl = true;
    else if (part === "meta" || part === "cmd" || part === "command") wantMeta = true;
    else if (part === "alt" || part === "option") wantAlt = true;
    else if (part === "shift") wantShift = true;
    else wantKey = part;
  }

  const hasCtrlOrMeta = event.ctrlKey || event.metaKey;
  if (wantMod && !hasCtrlOrMeta) return false;
  if (wantCtrl && !event.ctrlKey) return false;
  if (wantMeta && !event.metaKey) return false;
  if (!wantMod && !wantCtrl && event.ctrlKey) return false;
  if (!wantMod && !wantMeta && event.metaKey) return false;
  if (wantAlt !== event.altKey) return false;
  if (wantShift !== event.shiftKey) return false;

  if (!wantKey) return false;
  const actualKey = event.key.toLowerCase();
  if (wantKey === "space") return actualKey === " " || event.code === "Space";
  if (wantKey === "esc") return actualKey === "escape";
  if (wantKey === "plus") return actualKey === "+";
  return actualKey === wantKey;
}

export function useShortcuts(
  bindings: ZShortcutBinding[] | (() => ZShortcutBinding[]),
  target?: () => EventTarget | null,
): void {
  const resolveList = () => (typeof bindings === "function" ? bindings() : bindings);

  const onKeyDown = (raw: Event) => {
    const event = raw as KeyboardEvent;
    if (event.defaultPrevented) return;
    const inInput = isEditableTarget(event.target);
    for (const binding of resolveList()) {
      if (binding.enabled && !binding.enabled()) continue;
      if (inInput && !binding.allowInInputs) continue;
      if (!matchesShortcut(event, binding.combo)) continue;
      if (binding.preventDefault !== false) event.preventDefault();
      binding.handler(event);
      return;
    }
  };

  let attached: EventTarget | null = null;

  onMounted(() => {
    attached = target ? target() : typeof window !== "undefined" ? window : null;
    attached?.addEventListener("keydown", onKeyDown);
  });

  onBeforeUnmount(() => {
    attached?.removeEventListener("keydown", onKeyDown);
    attached = null;
  });
}
