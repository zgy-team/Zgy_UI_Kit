<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZCodeBlockProps {
  code: string;
  language?: string;
  title?: string;
  showLineNumbers?: boolean;
  maxHeight?: number | string;
  copyable?: boolean;
}

const props = withDefaults(defineProps<ZCodeBlockProps>(), {
  language: undefined,
  title: undefined,
  showLineNumbers: true,
  maxHeight: 260,
  copyable: true,
});

const emit = defineEmits<{
  copy: [code: string];
}>();

const copied = ref(false);
let copyTimer: ReturnType<typeof setTimeout> | null = null;
let unmounted = false;

const lines = computed(() => props.code.replace(/\r\n/g, "\n").split("\n"));

const bodyStyle = computed(() => ({
  maxHeight: typeof props.maxHeight === "number" ? `${props.maxHeight}px` : props.maxHeight,
}));

const onCopy = async () => {
  try {
    await navigator.clipboard?.writeText(props.code);
  } catch {
    // Clipboard may be unavailable in non-secure / headless contexts.
  }
  if (unmounted) return;
  copied.value = true;
  emit("copy", props.code);
  if (copyTimer) clearTimeout(copyTimer);
  copyTimer = setTimeout(() => {
    copied.value = false;
    copyTimer = null;
  }, 1500);
};

onBeforeUnmount(() => {
  unmounted = true;
  if (copyTimer) {
    clearTimeout(copyTimer);
    copyTimer = null;
  }
});
</script>

<template>
  <div class="zgy-code">
    <div v-if="title || language || copyable" class="zgy-code__header">
      <div class="zgy-code__meta">
        <span v-if="title" class="zgy-code__title">{{ title }}</span>
        <span v-if="language" class="zgy-code__lang">{{ language }}</span>
      </div>
      <button
        v-if="copyable"
        type="button"
        class="zgy-code__copy"
        :aria-label="copied ? 'Copied' : 'Copy code'"
        @click="onCopy"
      >
        <ZIcon :name="copied ? 'check' : 'copy'" :size="12" />
        <span>{{ copied ? "Copied" : "Copy" }}</span>
      </button>
    </div>
    <div class="zgy-code__body" :style="bodyStyle">
      <pre class="zgy-code__pre"><code class="zgy-code__content"><span
        v-for="(line, index) in lines"
        :key="index"
        class="zgy-code__line"
      ><span v-if="showLineNumbers" class="zgy-code__num" aria-hidden="true">{{ index + 1 }}</span><span class="zgy-code__text">{{ line || " " }}</span></span></code></pre>
    </div>
  </div>
</template>

<style scoped>
.zgy-code {
  display: flex;
  flex-direction: column;
  width: 100%;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  overflow: hidden;
}

.zgy-code__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 10px;
  border-bottom: 1px solid var(--zgy-hairline);
  background: var(--zgy-surface);
}

.zgy-code__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.zgy-code__title {
  font-size: var(--zgy-fs-caption);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-code__lang {
  padding: 1px 6px;
  border-radius: var(--zgy-r-pill);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-subtle);
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  text-transform: lowercase;
}

.zgy-code__copy {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 22px;
  padding: 0 8px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: 11px;
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-code__copy:hover {
  background: var(--zgy-control-hover);
}

.zgy-code__body {
  overflow: auto;
  padding: 10px 12px;
}

.zgy-code__pre {
  margin: 0;
  font-family: var(--zgy-font-mono);
  font-size: 12px;
  line-height: 1.55;
  color: var(--zgy-text);
}

.zgy-code__content {
  display: flex;
  flex-direction: column;
}

.zgy-code__line {
  display: flex;
  gap: 12px;
  white-space: pre;
}

.zgy-code__num {
  min-width: 20px;
  text-align: right;
  color: var(--zgy-subtle);
  user-select: none;
  font-variant-numeric: tabular-nums;
}

.zgy-code__text {
  flex: 1 1 auto;
}
</style>
