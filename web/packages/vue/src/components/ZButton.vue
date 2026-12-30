<script setup lang="ts">
import { watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { usePointerSpecular } from "../composables/usePointerSpecular";
import ZIcon from "./ZIcon.vue";

export type ZButtonVariant = "secondary" | "primary" | "ghost" | "danger" | "accent-outline";
export type ZButtonSize = "sm" | "md" | "lg";

export interface ZButtonProps {
  variant?: ZButtonVariant;
  size?: ZButtonSize;
  type?: "button" | "submit" | "reset";
  disabled?: boolean;
  loading?: boolean;
  active?: boolean;
  block?: boolean;
  icon?: ZgyIconName;
  iconOnly?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZButtonProps>(), {
  variant: "secondary",
  size: "md",
  type: "button",
  disabled: false,
  loading: false,
  active: false,
  block: false,
  icon: undefined,
  iconOnly: false,
  ariaLabel: undefined,
});

const emit = defineEmits<{
  click: [event: MouseEvent];
}>();

const specular = usePointerSpecular();

watch(
  () => props.disabled || props.loading,
  (inactive) => {
    if (inactive) specular.onPointerLeave();
  },
);

const onClick = (event: MouseEvent) => {
  if (props.disabled || props.loading) {
    event.preventDefault();
    return;
  }
  emit("click", event);
};
</script>

<template>
  <button
    :type="type"
    class="zgy-btn zgy-specular"
    :class="[
      `zgy-btn--${variant}`,
      `zgy-btn--${size}`,
      {
        'zgy-btn--active': active,
        'zgy-btn--block': block,
        'zgy-btn--icon-only': iconOnly,
        'zgy-btn--loading': loading,
      },
    ]"
    :disabled="disabled || loading"
    :aria-busy="loading ? 'true' : undefined"
    :aria-pressed="active ? 'true' : undefined"
    :aria-label="ariaLabel"
    :data-zgy-hover="specular.isHovered.value ? 'true' : undefined"
    @pointerenter="specular.onPointerEnter"
    @pointermove="specular.onPointerMove"
    @pointerleave="specular.onPointerLeave"
    @click="onClick"
  >
    <span v-if="loading" class="zgy-btn__spinner" aria-hidden="true" />
    <ZIcon v-else-if="icon" :name="icon" :size="size === 'sm' ? 14 : 15" />
    <span v-if="!iconOnly && $slots.default" class="zgy-btn__label">
      <slot />
    </span>
  </button>
</template>

<style scoped>
.zgy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--zgy-sp-sm);
  min-height: var(--zgy-h-md);
  padding: var(--zgy-ctrl-button-pad-y) var(--zgy-ctrl-button-pad-x);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-btn-border);
  background: linear-gradient(180deg, var(--zgy-btn-top), var(--zgy-btn-bottom));
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  transition:
    transform 210ms var(--zgy-ease-spring),
    opacity 160ms var(--zgy-ease-smooth),
    border-color 160ms var(--zgy-ease-smooth),
    background-color 160ms var(--zgy-ease-smooth);
}

.zgy-btn--sm {
  min-height: var(--zgy-h-sm);
  padding: 2px 10px;
  font-size: var(--zgy-fs-small);
}

.zgy-btn--lg {
  min-height: var(--zgy-h-lg);
  padding: 4px 18px;
  font-size: var(--zgy-fs-section);
}

.zgy-btn--block {
  display: flex;
  width: 100%;
}

.zgy-btn--icon-only {
  width: var(--zgy-h-md);
  padding: 0;
}

.zgy-btn--icon-only.zgy-btn--sm {
  width: var(--zgy-h-sm);
}

.zgy-btn--icon-only.zgy-btn--lg {
  width: var(--zgy-h-lg);
}

.zgy-btn:hover:not(:disabled) {
  background: linear-gradient(180deg, var(--zgy-btn-hover-top), var(--zgy-btn-hover-bottom));
  border-color: var(--zgy-btn-hover-border);
}

.zgy-btn:active:not(:disabled) {
  transform: translateY(0.5px) scale(0.962);
  background: var(--zgy-input);
  border-color: var(--zgy-border);
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.28);
}

.zgy-btn--active:not(:disabled) {
  background: var(--zgy-selected);
  border-color: var(--zgy-highlight);
  color: var(--zgy-text);
  font-weight: var(--zgy-fw-section);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.zgy-btn--primary {
  background: linear-gradient(180deg, var(--zgy-primary-start), var(--zgy-primary-end));
  border-color: var(--zgy-primary-border);
  color: var(--zgy-accent-text);
  font-weight: var(--zgy-fw-heading);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 1px 3px rgba(0, 0, 0, 0.24);
}

.zgy-btn--primary:hover:not(:disabled) {
  background: var(--zgy-accent-hover);
  border-color: var(--zgy-primary-border);
}

.zgy-btn--primary:active:not(:disabled) {
  background: var(--zgy-accent);
  border-color: var(--zgy-accent);
}

.zgy-btn--ghost {
  background: transparent;
  border-color: transparent;
  box-shadow: none;
  color: var(--zgy-text);
}

.zgy-btn--ghost:hover:not(:disabled) {
  background: var(--zgy-control-hover);
  border-color: var(--zgy-soft-border);
}

.zgy-btn--ghost:active:not(:disabled) {
  background: var(--zgy-input);
  border-color: var(--zgy-soft-border);
}

.zgy-btn--danger {
  background: var(--zgy-danger-bg);
  border-color: var(--zgy-danger-border);
  color: var(--zgy-danger);
  box-shadow: none;
  font-weight: var(--zgy-fw-section);
}

.zgy-btn--danger:hover:not(:disabled) {
  border-color: var(--zgy-danger);
}

.zgy-btn--danger:active:not(:disabled) {
  background: var(--zgy-danger-border);
  color: var(--zgy-text);
}

.zgy-btn--accent-outline {
  background: var(--zgy-control-bg);
  border-color: var(--zgy-btn-border);
  color: var(--zgy-text);
  box-shadow: none;
}

.zgy-btn--accent-outline:hover:not(:disabled) {
  background: var(--zgy-control-hover);
  border-color: var(--zgy-accent);
}

.zgy-btn:disabled {
  background: var(--zgy-surface);
  border-color: var(--zgy-soft-border);
  color: var(--zgy-disabled);
  box-shadow: none;
  cursor: not-allowed;
  transform: none;
}

.zgy-btn--ghost:disabled {
  background: transparent;
  border-color: transparent;
}

.zgy-btn__label {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-xs);
}

.zgy-btn__spinner {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
  animation: zgy-spin 0.72s linear infinite;
}

[data-zgy-motion="reduced"] .zgy-btn__spinner,
[data-zgy-quality="minimal"] .zgy-btn__spinner {
  animation-duration: 2.4s;
}

[data-zgy-motion="reduced"] .zgy-btn,
[data-zgy-quality="minimal"] .zgy-btn {
  transition: none;
}

@keyframes zgy-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
