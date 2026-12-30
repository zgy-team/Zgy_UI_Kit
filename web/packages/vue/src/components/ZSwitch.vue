<script setup lang="ts">
export interface ZSwitchProps {
  modelValue: boolean;
  disabled?: boolean;
  label?: string;
  size?: "sm" | "md";
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSwitchProps>(), {
  disabled: false,
  label: undefined,
  size: "md",
  ariaLabel: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  change: [value: boolean];
}>();

const toggle = () => {
  if (props.disabled) return;
  const next = !props.modelValue;
  emit("update:modelValue", next);
  emit("change", next);
};
</script>

<template>
  <button
    type="button"
    role="switch"
    class="zgy-switch"
    :class="[
      `zgy-switch--${size}`,
      {
        'zgy-switch--on': modelValue,
        'zgy-switch--disabled': disabled,
      },
    ]"
    :aria-checked="modelValue ? 'true' : 'false'"
    :aria-label="ariaLabel || label"
    :disabled="disabled"
    @click="toggle"
  >
    <span class="zgy-switch__track" aria-hidden="true">
      <span class="zgy-switch__thumb" />
    </span>
    <span v-if="label || $slots.default" class="zgy-switch__label">
      <slot>{{ label }}</slot>
    </span>
  </button>
</template>

<style scoped>
.zgy-switch {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  cursor: pointer;
  user-select: none;
}

.zgy-switch--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-switch__track {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 38px;
  height: 22px;
  padding: 2px;
  border-radius: var(--zgy-r-pill);
  background: var(--zgy-input);
  border: 1px solid var(--zgy-border);
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.28);
  transition:
    background-color var(--zgy-dur-selection) var(--zgy-ease-standard),
    border-color var(--zgy-dur-selection) var(--zgy-ease-standard);
}

.zgy-switch--sm .zgy-switch__track {
  width: 32px;
  height: 18px;
}

.zgy-switch--on .zgy-switch__track {
  background: var(--zgy-accent);
  border-color: var(--zgy-primary-border);
}

.zgy-switch--disabled .zgy-switch__track {
  background: var(--zgy-surface);
  border-color: var(--zgy-soft-border);
  box-shadow: none;
}

.zgy-switch__thumb {
  width: 16px;
  height: 16px;
  border-radius: 999px;
  background: #d5d9e0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.36);
  transform: translateX(0);
  transition:
    transform 260ms var(--zgy-ease-spring),
    width 140ms var(--zgy-ease-smooth),
    background-color 220ms var(--zgy-ease-smooth);
}

.zgy-switch--sm .zgy-switch__thumb {
  width: 12px;
  height: 12px;
}

.zgy-switch:active:not(:disabled) .zgy-switch__thumb {
  width: 19px;
}

.zgy-switch--sm:active:not(:disabled) .zgy-switch__thumb {
  width: 15px;
}

.zgy-switch--on .zgy-switch__thumb {
  transform: translateX(16px);
  background: #f5f7fa;
}

.zgy-switch--on:active:not(:disabled) .zgy-switch__thumb {
  transform: translateX(13px);
}

[data-zgy-motion="reduced"] .zgy-switch:active:not(:disabled) .zgy-switch__thumb,
[data-zgy-quality="minimal"] .zgy-switch:active:not(:disabled) .zgy-switch__thumb {
  width: 16px;
}

[data-zgy-motion="reduced"] .zgy-switch--sm:active:not(:disabled) .zgy-switch__thumb,
[data-zgy-quality="minimal"] .zgy-switch--sm:active:not(:disabled) .zgy-switch__thumb {
  width: 12px;
}

[data-zgy-motion="reduced"] .zgy-switch--on:active:not(:disabled) .zgy-switch__thumb,
[data-zgy-quality="minimal"] .zgy-switch--on:active:not(:disabled) .zgy-switch__thumb {
  transform: translateX(16px);
}

.zgy-switch--sm.zgy-switch--on .zgy-switch__thumb {
  transform: translateX(14px);
}

.zgy-switch--sm.zgy-switch--on:active:not(:disabled) .zgy-switch__thumb {
  transform: translateX(11px);
}

.zgy-switch--disabled .zgy-switch__thumb {
  background: var(--zgy-disabled);
  box-shadow: none;
}
</style>
