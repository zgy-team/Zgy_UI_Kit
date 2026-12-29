<script setup lang="ts">
import { computed } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "./ZIcon.vue";

export type ZAlertTone = "info" | "success" | "warning" | "danger";

export interface ZAlertProps {
  tone?: ZAlertTone;
  title?: string;
  description?: string;
  closable?: boolean;
}

const props = withDefaults(defineProps<ZAlertProps>(), {
  tone: "info",
  title: undefined,
  description: undefined,
  closable: false,
});

const emit = defineEmits<{
  close: [];
}>();

const iconName = computed<ZgyIconName>(() => {
  if (props.tone === "success") return "success";
  if (props.tone === "warning") return "warning";
  if (props.tone === "danger") return "error";
  return "info";
});
</script>

<template>
  <div class="zgy-alert" :class="`zgy-alert--${tone}`" role="alert">
    <ZIcon :name="iconName" :size="15" class="zgy-alert__icon" />
    <div class="zgy-alert__content">
      <div v-if="title" class="zgy-alert__title">{{ title }}</div>
      <div v-if="description || $slots.default" class="zgy-alert__desc">
        <slot>{{ description }}</slot>
      </div>
      <div v-if="$slots.actions" class="zgy-alert__actions">
        <slot name="actions" />
      </div>
    </div>
    <button
      v-if="closable"
      type="button"
      class="zgy-alert__close"
      aria-label="Close alert"
      @click="emit('close')"
    >
      <ZIcon name="close" :size="12" />
    </button>
  </div>
</template>

<style scoped>
.zgy-alert {
  display: flex;
  align-items: flex-start;
  gap: var(--zgy-sp-md);
  padding: var(--zgy-sp-lg) var(--zgy-sp-xl);
  border-radius: var(--zgy-r-md);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
}

.zgy-alert--info {
  background: color-mix(in srgb, var(--zgy-selected) 68%, transparent);
  border-color: var(--zgy-highlight);
}

.zgy-alert--success {
  background: var(--zgy-good-bg);
  border-color: var(--zgy-good-border);
}

.zgy-alert--warning {
  background: var(--zgy-warn-bg);
  border-color: var(--zgy-warn-border);
}

.zgy-alert--danger {
  background: var(--zgy-danger-bg);
  border-color: var(--zgy-danger-border);
}

.zgy-alert__icon {
  margin-top: 2px;
  flex-shrink: 0;
  color: var(--zgy-accent);
}

.zgy-alert--success .zgy-alert__icon {
  color: var(--zgy-good);
}

.zgy-alert--warning .zgy-alert__icon {
  color: var(--zgy-warn);
}

.zgy-alert--danger .zgy-alert__icon {
  color: var(--zgy-danger);
}

.zgy-alert__content {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.zgy-alert__title {
  font-size: var(--zgy-fs-body);
  font-weight: var(--zgy-fw-section);
  line-height: 1.35;
}

.zgy-alert__desc {
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  line-height: 1.45;
}

.zgy-alert__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--zgy-sp-sm);
  margin-top: 6px;
}

.zgy-alert__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: 0;
  border-radius: var(--zgy-r-xs);
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-alert__close:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}
</style>
