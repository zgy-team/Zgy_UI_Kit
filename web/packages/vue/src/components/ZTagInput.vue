<script setup lang="ts">
import { computed, ref } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZTagInputProps {
  modelValue: string[];
  placeholder?: string;
  maxTags?: number;
  allowDuplicates?: boolean;
  disabled?: boolean;
  readonly?: boolean;
  delimiter?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZTagInputProps>(), {
  placeholder: "Add tag…",
  maxTags: undefined,
  allowDuplicates: false,
  disabled: false,
  readonly: false,
  delimiter: ",",
  ariaLabel: "Tag input",
});

const emit = defineEmits<{
  "update:modelValue": [tags: string[]];
  add: [tag: string];
  remove: [tag: string, index: number];
}>();

const inputRef = ref<HTMLInputElement | null>(null);
const draft = ref("");

const canEdit = computed(() => !props.disabled && !props.readonly);
const atLimit = computed(() => props.maxTags !== undefined && props.modelValue.length >= props.maxTags);

const addTag = (raw: string) => {
  if (!canEdit.value) return;
  const tag = raw.trim();
  if (!tag) return;
  if (props.maxTags !== undefined && props.modelValue.length >= props.maxTags) return;
  if (!props.allowDuplicates && props.modelValue.includes(tag)) return;
  const next = [...props.modelValue, tag];
  emit("update:modelValue", next);
  emit("add", tag);
};

const addMany = (raw: string) => {
  if (!canEdit.value) return;
  const parts = props.delimiter ? raw.split(props.delimiter) : [raw];
  const next = [...props.modelValue];
  const added: string[] = [];
  for (const part of parts) {
    const tag = part.trim();
    if (!tag) continue;
    if (props.maxTags !== undefined && next.length >= props.maxTags) break;
    if (!props.allowDuplicates && next.includes(tag)) continue;
    next.push(tag);
    added.push(tag);
  }
  if (added.length > 0) {
    emit("update:modelValue", next);
    for (const tag of added) emit("add", tag);
  }
};

const removeAt = (index: number) => {
  if (!canEdit.value) return;
  const target = props.modelValue[index];
  if (target === undefined) return;
  const next = props.modelValue.filter((_, i) => i !== index);
  emit("update:modelValue", next);
  emit("remove", target, index);
};

const onKeyDown = (e: KeyboardEvent) => {
  if (!canEdit.value) return;
  if (e.key === "Enter" || (props.delimiter && e.key === props.delimiter)) {
    e.preventDefault();
    const val = draft.value;
    draft.value = "";
    addTag(val);
  } else if (e.key === "Backspace" && draft.value.length === 0 && props.modelValue.length > 0) {
    e.preventDefault();
    removeAt(props.modelValue.length - 1);
  }
};

const onInput = (e: Event) => {
  const input = e.target as HTMLInputElement;
  const val = input.value;
  if (props.delimiter && val.includes(props.delimiter)) {
    const parts = val.split(props.delimiter);
    const tail = parts.pop() ?? "";
    addMany(parts.join(props.delimiter));
    draft.value = tail;
    input.value = tail;
  } else {
    draft.value = val;
  }
};

const onPaste = (e: ClipboardEvent) => {
  if (!canEdit.value) return;
  const text = e.clipboardData?.getData("text") ?? "";
  if (props.delimiter && text.includes(props.delimiter)) {
    e.preventDefault();
    const combined = `${draft.value}${text}`;
    const parts = combined.split(props.delimiter);
    const tail = parts.pop() ?? "";
    addMany(parts.join(props.delimiter));
    draft.value = tail;
    if (inputRef.value) inputRef.value.value = tail;
  }
};

const focusInput = () => {
  if (!props.disabled) inputRef.value?.focus();
};
</script>

<template>
  <div
    class="zgy-taginput"
    :class="{
      'zgy-taginput--disabled': disabled,
      'zgy-taginput--readonly': readonly,
    }"
    @click="focusInput"
  >
    <span
      v-for="(tag, index) in modelValue"
      :key="`${tag}-${index}`"
      class="zgy-taginput__chip"
    >
      <span class="zgy-taginput__label">{{ tag }}</span>
      <button
        v-if="canEdit"
        type="button"
        class="zgy-taginput__remove"
        :aria-label="`Remove ${tag}`"
        @click.stop="removeAt(index)"
      >
        <ZIcon name="close" :size="10" />
      </button>
    </span>
    <input
      ref="inputRef"
      :value="draft"
      type="text"
      class="zgy-taginput__input"
      :placeholder="atLimit ? '' : placeholder"
      :disabled="disabled || atLimit"
      :readonly="readonly"
      :aria-label="ariaLabel"
      @input="onInput"
      @keydown="onKeyDown"
      @paste="onPaste"
    />
  </div>
</template>

<style scoped>
.zgy-taginput {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  min-height: 32px;
  padding: 4px 7px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  cursor: text;
}

.zgy-taginput:focus-within {
  border-color: var(--zgy-accent);
}

.zgy-taginput--disabled,
.zgy-taginput--readonly {
  opacity: 0.65;
  cursor: not-allowed;
}

.zgy-taginput__chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  height: 22px;
  padding: 0 6px 0 8px;
  border-radius: var(--zgy-r-pill);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-caption);
  line-height: 1;
}

.zgy-taginput__label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-taginput__remove {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-taginput__remove:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-taginput__input {
  flex: 1 1 80px;
  min-width: 60px;
  height: 22px;
  padding: 0 2px;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
}

.zgy-taginput__input::placeholder {
  color: var(--zgy-subtle);
}
</style>
