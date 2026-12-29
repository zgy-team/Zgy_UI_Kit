<script setup lang="ts">
export interface ZTextareaProps {
  modelValue?: string;
  placeholder?: string;
  rows?: number;
  disabled?: boolean;
  readonly?: boolean;
  monospace?: boolean;
  ariaLabel?: string;
}

withDefaults(defineProps<ZTextareaProps>(), {
  modelValue: "",
  placeholder: "",
  rows: 4,
  disabled: false,
  readonly: false,
  monospace: false,
  ariaLabel: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: string];
}>();

const onInput = (e: Event) => {
  emit("update:modelValue", (e.target as HTMLTextAreaElement).value);
};
</script>

<template>
  <textarea
    class="zgy-textarea"
    :class="{ 'zgy-textarea--mono': monospace }"
    :value="modelValue"
    :placeholder="placeholder"
    :rows="rows"
    :disabled="disabled"
    :readonly="readonly"
    :aria-label="ariaLabel"
    @input="onInput"
  />
</template>

<style scoped>
.zgy-textarea {
  width: 100%;
  padding: var(--zgy-sp-sm) var(--zgy-ctrl-field-pad-x);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  line-height: 1.5;
  resize: vertical;
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-textarea--mono {
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-small);
}

.zgy-textarea::placeholder {
  color: var(--zgy-subtle);
}

.zgy-textarea:hover:not(:disabled):not(:read-only) {
  border-color: var(--zgy-highlight);
}

.zgy-textarea:focus:not(:disabled) {
  outline: none;
  border-color: var(--zgy-accent);
}

.zgy-textarea:read-only {
  background: var(--zgy-surface);
  color: var(--zgy-subtle);
}

.zgy-textarea:disabled {
  background: var(--zgy-surface);
  border-color: var(--zgy-soft-border);
  color: var(--zgy-disabled);
  cursor: not-allowed;
}
</style>
