<script setup lang="ts">
export type ZBadgeTone = "neutral" | "info" | "success" | "warning" | "danger";

export interface ZBadgeProps {
  tone?: ZBadgeTone;
  dot?: boolean;
}

withDefaults(defineProps<ZBadgeProps>(), {
  tone: "neutral",
  dot: false,
});
</script>

<template>
  <span class="zgy-badge" :class="`zgy-badge--${tone}`">
    <span v-if="dot" class="zgy-badge__dot" aria-hidden="true" />
    <slot />
  </span>
</template>

<style scoped>
.zgy-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px var(--zgy-sp-md);
  border-radius: var(--zgy-r-md);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-muted);
  font-size: var(--zgy-fs-caption);
  font-weight: var(--zgy-fw-kicker);
  font-variant-numeric: tabular-nums;
  line-height: 1.3;
  white-space: nowrap;
}

.zgy-badge__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.zgy-badge--info {
  background: var(--zgy-selected);
  border-color: var(--zgy-highlight);
  color: var(--zgy-text);
}

.zgy-badge--success {
  background: var(--zgy-good-bg);
  border-color: var(--zgy-good-border);
  color: var(--zgy-good);
}

.zgy-badge--warning {
  background: var(--zgy-warn-bg);
  border-color: var(--zgy-warn-border);
  color: var(--zgy-warn);
}

.zgy-badge--danger {
  background: var(--zgy-danger-bg);
  border-color: var(--zgy-danger-border);
  color: var(--zgy-danger);
}
</style>
