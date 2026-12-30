<script setup lang="ts">
import { computed, ref } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZDropZoneProps {
  title?: string;
  description?: string;
  accept?: string;
  multiple?: boolean;
  disabled?: boolean;
  compact?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZDropZoneProps>(), {
  title: "Drop files here",
  description: "or click to browse",
  accept: undefined,
  multiple: true,
  disabled: false,
  compact: false,
  ariaLabel: "File drop zone",
});

const emit = defineEmits<{
  "drop-files": [files: File[]];
  "select-files": [files: File[]];
}>();

const inputRef = ref<HTMLInputElement | null>(null);
const dragDepth = ref(0);

const isActive = computed(() => dragDepth.value > 0 && !props.disabled);

const onDragEnter = (e: DragEvent) => {
  e.preventDefault();
  if (props.disabled) return;
  dragDepth.value += 1;
};

const onDragOver = (e: DragEvent) => {
  e.preventDefault();
};

const onDragLeave = (e: DragEvent) => {
  e.preventDefault();
  if (dragDepth.value > 0) dragDepth.value -= 1;
};

const matchesAccept = (file: File, accept?: string): boolean => {
  if (!accept || !accept.trim()) return true;
  const tokens = accept
    .split(",")
    .map((t) => t.trim().toLowerCase())
    .filter(Boolean);
  if (tokens.length === 0) return true;
  const name = file.name.toLowerCase();
  const mime = (file.type || "").toLowerCase();
  return tokens.some((token) => {
    if (token.startsWith(".")) return name.endsWith(token);
    if (token.endsWith("/*")) return mime.startsWith(token.slice(0, -1));
    return mime === token;
  });
};

const onDrop = (e: DragEvent) => {
  e.preventDefault();
  dragDepth.value = 0;
  if (props.disabled) return;
  const raw = Array.from(e.dataTransfer?.files ?? []);
  const filtered = raw.filter((f) => matchesAccept(f, props.accept));
  const files = props.multiple ? filtered : filtered.slice(0, 1);
  if (files.length > 0) emit("drop-files", files);
};

const openPicker = () => {
  if (props.disabled) return;
  inputRef.value?.click();
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled) return;
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    openPicker();
  }
};

const onChange = (e: Event) => {
  const input = e.target as HTMLInputElement;
  const files = Array.from(input.files ?? []);
  if (files.length > 0) emit("select-files", files);
  input.value = "";
};
</script>

<template>
  <div
    class="zgy-dropzone"
    :class="{
      'zgy-dropzone--active': isActive,
      'zgy-dropzone--compact': compact,
      'zgy-dropzone--disabled': disabled,
    }"
    role="button"
    :tabindex="disabled ? -1 : 0"
    :aria-label="ariaLabel"
    :aria-disabled="disabled ? 'true' : undefined"
    @dragenter="onDragEnter"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
    @click="openPicker"
    @keydown="onKeyDown"
  >
    <input
      ref="inputRef"
      type="file"
      class="zgy-sr-only"
      :accept="accept"
      :multiple="multiple"
      :disabled="disabled"
      tabindex="-1"
      @change="onChange"
    />
    <slot :active="isActive">
      <ZIcon name="folder" :size="compact ? 16 : 20" class="zgy-dropzone__icon" />
      <div class="zgy-dropzone__copy">
        <div class="zgy-dropzone__title">{{ title }}</div>
        <div v-if="description" class="zgy-dropzone__desc">{{ description }}</div>
      </div>
    </slot>
  </div>
</template>

<style scoped>
.zgy-dropzone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 20px 16px;
  border-radius: var(--zgy-r-panel);
  border: 1.5px dashed var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  text-align: center;
  cursor: pointer;
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-dropzone--compact {
  flex-direction: row;
  justify-content: flex-start;
  text-align: left;
  padding: 10px 12px;
  gap: 10px;
}

.zgy-dropzone:hover:not(.zgy-dropzone--disabled),
.zgy-dropzone--active {
  border-color: var(--zgy-accent);
  background: var(--zgy-selected);
}

.zgy-dropzone--disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.zgy-dropzone__icon {
  color: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-dropzone__copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.zgy-dropzone__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
}

.zgy-dropzone__desc {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
}
</style>
