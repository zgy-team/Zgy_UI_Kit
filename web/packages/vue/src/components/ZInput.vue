<script setup lang="ts">
import { ref } from "vue";
import ZIcon from "./ZIcon.vue";

export type ZInputStatus = "default" | "error" | "warning" | "success";
export type ZInputSize = "sm" | "md" | "lg";

export interface ZInputProps {
  modelValue?: string;
  placeholder?: string;
  type?: "text" | "password" | "email" | "url" | "search";
  size?: ZInputSize;
  status?: ZInputStatus;
  disabled?: boolean;
  readonly?: boolean;
  clearable?: boolean;
  ariaLabel?: string;
  id?: string;
}

const props = withDefaults(defineProps<ZInputProps>(), {
  modelValue: "",
  placeholder: "",
  type: "text",
  size: "sm",
  status: "default",
  disabled: false,
  readonly: false,
  clearable: false,
  ariaLabel: undefined,
  id: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: string];
  clear: [];
  focus: [event: FocusEvent];
  blur: [event: FocusEvent];
  keydown: [event: KeyboardEvent];
}>();

const inputRef = ref<HTMLInputElement | null>(null);

const onInput = (e: Event) => {
  emit("update:modelValue", (e.target as HTMLInputElement).value);
};

const onClear = () => {
  emit("update:modelValue", "");
  emit("clear");
  inputRef.value?.focus();
};

const focus = () => inputRef.value?.focus();
defineExpose({ focus, inputRef });
</script>

<template>
  <div
    class="zgy-field"
    :class="[
      `zgy-field--${size}`,
      status !== 'default' ? `zgy-field--${status}` : undefined,
      {
        'zgy-field--disabled': disabled,
        'zgy-field--readonly': readonly,
      },
    ]"
  >
    <span v-if="$slots.prefix" class="zgy-field__affix">
      <slot name="prefix" />
    </span>
    <input
      :id="id"
      ref="inputRef"
      class="zgy-field__input"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="readonly"
      :aria-label="ariaLabel"
      :aria-invalid="status === 'error' ? 'true' : undefined"
      @input="onInput"
      @focus="emit('focus', $event)"
      @blur="emit('blur', $event)"
      @keydown="emit('keydown', $event)"
    />
    <button
      v-if="clearable && modelValue && !disabled && !readonly"
      type="button"
      class="zgy-field__clear"
      aria-label="Clear"
      @click="onClear"
    >
      <ZIcon name="close" :size="12" />
    </button>
    <span v-if="$slots.suffix" class="zgy-field__affix">
      <slot name="suffix" />
    </span>
  </div>
</template>

<style scoped>
.zgy-field {
  display: inline-flex;
  align-items: center;
  width: 100%;
  min-height: var(--zgy-h-sm);
  padding: 0 var(--zgy-ctrl-field-pad-x);
  gap: var(--zgy-sp-sm);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  transition:
    border-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-field--md {
  min-height: var(--zgy-h-md);
}

.zgy-field--lg {
  min-height: var(--zgy-h-lg);
}

.zgy-field:hover:not(.zgy-field--disabled):not(.zgy-field--readonly) {
  border-color: var(--zgy-highlight);
}

.zgy-field:focus-within:not(.zgy-field--disabled) {
  border-color: var(--zgy-accent);
}

.zgy-field--error {
  border-color: var(--zgy-danger);
}

.zgy-field--warning {
  border-color: var(--zgy-warn);
}

.zgy-field--success {
  border-color: var(--zgy-good);
}

.zgy-field--readonly {
  background: var(--zgy-surface);
  color: var(--zgy-subtle);
}

.zgy-field--disabled {
  background: var(--zgy-surface);
  border-color: var(--zgy-soft-border);
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-field__input {
  flex: 1 1 auto;
  min-width: 0;
  width: 100%;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  line-height: 1.4;
}

.zgy-field__input::placeholder {
  color: var(--zgy-subtle);
}

.zgy-field__input:disabled {
  cursor: not-allowed;
}

.zgy-field__input:focus-visible {
  outline: none;
}

.zgy-field__affix {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  color: var(--zgy-muted);
}

.zgy-field__clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-field__clear:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}
</style>
