<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZCheckboxProps {
  modelValue?: boolean;
  indeterminate?: boolean;
  disabled?: boolean;
  label?: string;
  variant?: "default" | "task";
  id?: string;
}

const props = withDefaults(defineProps<ZCheckboxProps>(), {
  modelValue: false,
  indeterminate: false,
  disabled: false,
  label: undefined,
  variant: "default",
  id: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  change: [value: boolean];
}>();

const inputRef = ref<HTMLInputElement | null>(null);

const syncIndeterminate = () => {
  if (inputRef.value) {
    inputRef.value.indeterminate = props.indeterminate;
  }
};

onMounted(syncIndeterminate);
watch(() => props.indeterminate, syncIndeterminate);

const onChange = (e: Event) => {
  const checked = (e.target as HTMLInputElement).checked;
  emit("update:modelValue", checked);
  emit("change", checked);
};
</script>

<template>
  <label
    class="zgy-check"
    :class="[
      `zgy-check--${variant}`,
      {
        'zgy-check--checked': modelValue,
        'zgy-check--indeterminate': indeterminate,
        'zgy-check--disabled': disabled,
      },
    ]"
  >
    <input
      :id="id"
      ref="inputRef"
      class="zgy-check__native"
      type="checkbox"
      :checked="modelValue"
      :disabled="disabled"
      @change="onChange"
    />
    <span class="zgy-check__box" aria-hidden="true">
      <ZIcon v-if="indeterminate" name="minus" :size="11" :stroke-width="2.2" class="zgy-check__glyph" />
      <ZIcon v-else-if="modelValue" name="check" :size="11" :stroke-width="2.2" class="zgy-check__glyph" />
    </span>
    <span v-if="label || $slots.default" class="zgy-check__label">
      <slot>{{ label }}</slot>
    </span>
  </label>
</template>

<style scoped>
.zgy-check {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-body);
  cursor: pointer;
  user-select: none;
}

.zgy-check--task {
  width: 100%;
  padding: 6px 8px;
  border-radius: var(--zgy-r-tile);
  background: var(--zgy-control-bg);
  border: 1px solid transparent;
  transition:
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-check--task:hover:not(.zgy-check--disabled) {
  border-color: var(--zgy-highlight);
}

.zgy-check--task.zgy-check--checked {
  background: var(--zgy-selected);
}

.zgy-check--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-check__native {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}

.zgy-check__box {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  border-radius: var(--zgy-r-xs);
  border: 1px solid var(--zgy-highlight);
  background: var(--zgy-input);
  color: var(--zgy-accent-text);
  transition:
    background-color var(--zgy-dur-press) var(--zgy-ease-standard),
    border-color var(--zgy-dur-press) var(--zgy-ease-standard);
}

.zgy-check:hover:not(.zgy-check--disabled) .zgy-check__box {
  border-color: var(--zgy-accent);
}

.zgy-check__native:focus-visible + .zgy-check__box {
  outline: 2px solid var(--zgy-accent);
  outline-offset: 2px;
}

.zgy-check--checked .zgy-check__box,
.zgy-check--indeterminate .zgy-check__box {
  background: var(--zgy-accent);
  border-color: var(--zgy-accent);
}

.zgy-check--checked:hover:not(.zgy-check--disabled) .zgy-check__box {
  background: var(--zgy-accent-hover);
  border-color: var(--zgy-accent-hover);
}

.zgy-check--disabled .zgy-check__box {
  background: var(--zgy-surface);
  border-color: var(--zgy-soft-border);
}

.zgy-check--disabled.zgy-check--checked .zgy-check__box,
.zgy-check--disabled.zgy-check--indeterminate .zgy-check__box {
  background: var(--zgy-disabled);
  border-color: var(--zgy-disabled);
}

.zgy-check__glyph {
  animation: zgy-check-pop var(--zgy-dur-selection) var(--zgy-ease-emphasized);
}

[data-zgy-motion="reduced"] .zgy-check__glyph,
[data-zgy-quality="minimal"] .zgy-check__glyph {
  animation: none;
}

@keyframes zgy-check-pop {
  from { transform: scale(0.45); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
</style>
