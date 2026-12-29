<script setup lang="ts">
import { ref } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZSearchFieldProps {
  modelValue?: string;
  placeholder?: string;
  disabled?: boolean;
  readonly?: boolean;
  shortcut?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSearchFieldProps>(), {
  modelValue: "",
  placeholder: "Search…",
  disabled: false,
  readonly: false,
  shortcut: undefined,
  ariaLabel: "Search",
});

const emit = defineEmits<{
  "update:modelValue": [value: string];
  clear: [];
  submit: [value: string];
}>();

const inputRef = ref<HTMLInputElement | null>(null);

const onInput = (e: Event) => {
  emit("update:modelValue", (e.target as HTMLInputElement).value);
};

const clear = () => {
  emit("update:modelValue", "");
  emit("clear");
  inputRef.value?.focus();
};

const onKeyDown = (e: KeyboardEvent) => {
  if (e.key === "Escape" && props.modelValue && !props.readonly && !props.disabled) {
    e.preventDefault();
    clear();
  } else if (e.key === "Enter") {
    emit("submit", props.modelValue);
  }
};

const focus = () => inputRef.value?.focus();
defineExpose({ focus, inputRef });
</script>

<template>
  <div
    class="zgy-search"
    :class="{ 'zgy-search--disabled': disabled, 'zgy-search--readonly': readonly }"
  >
    <ZIcon name="search" :size="14" class="zgy-search__icon" />
    <input
      ref="inputRef"
      class="zgy-search__input"
      type="text"
      role="searchbox"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="readonly"
      :aria-label="ariaLabel"
      @input="onInput"
      @keydown="onKeyDown"
    />
    <kbd v-if="shortcut && !modelValue" class="zgy-search__kbd">{{ shortcut }}</kbd>
    <button
      v-if="modelValue && !disabled && !readonly"
      type="button"
      class="zgy-search__clear"
      aria-label="Clear search"
      @click="clear"
    >
      <ZIcon name="close" :size="12" />
    </button>
    <span v-else class="zgy-search__spacer" aria-hidden="true" />
  </div>
</template>

<style scoped>
.zgy-search {
  display: inline-flex;
  align-items: center;
  width: 100%;
  min-height: var(--zgy-h-sm);
  padding: 0 6px 0 9px;
  gap: var(--zgy-sp-sm);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-search:hover:not(.zgy-search--disabled):not(.zgy-search--readonly) {
  border-color: var(--zgy-highlight);
}

.zgy-search:focus-within:not(.zgy-search--disabled) {
  border-color: var(--zgy-accent);
}

.zgy-search--disabled {
  background: var(--zgy-surface);
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-search__icon {
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-search__input {
  flex: 1 1 auto;
  min-width: 0;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: var(--zgy-fs-body);
}

.zgy-search__input::placeholder {
  color: var(--zgy-subtle);
}

.zgy-search__kbd {
  padding: 1px 5px;
  border-radius: var(--zgy-r-xs);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-surface);
  color: var(--zgy-subtle);
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  line-height: 1.4;
}

.zgy-search__clear {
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

.zgy-search__clear:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-search__spacer {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}
</style>
