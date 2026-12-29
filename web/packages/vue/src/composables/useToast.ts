import { readonly, ref } from "vue";

export type ZToastTone = "info" | "success" | "warning" | "danger";

export interface ZToastAction {
  label: string;
  onClick: () => void;
}

export interface ZToastItem {
  id: number;
  title: string;
  message?: string;
  tone: ZToastTone;
  duration: number;
  action?: ZToastAction;
}

const MAX_TOASTS = 5;
const toasts = ref<ZToastItem[]>([]);
let nextId = 0;

export function pushToast(options: {
  title: string;
  message?: string;
  tone?: ZToastTone;
  duration?: number;
  action?: ZToastAction;
}): number {
  nextId += 1;
  const item: ZToastItem = {
    id: nextId,
    title: options.title,
    message: options.message,
    tone: options.tone ?? "info",
    duration: options.duration ?? 3600,
    action: options.action,
  };
  const next = [...toasts.value, item];
  toasts.value = next.length > MAX_TOASTS ? next.slice(next.length - MAX_TOASTS) : next;
  return item.id;
}

export function dismissToast(id: number): void {
  toasts.value = toasts.value.filter((item) => item.id !== id);
}

export function clearToasts(): void {
  toasts.value = [];
}

export function useToast() {
  return {
    toasts: readonly(toasts),
    push: pushToast,
    dismiss: dismissToast,
    clear: clearToasts,
  };
}
