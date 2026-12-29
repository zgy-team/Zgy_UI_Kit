<script setup lang="ts">
export type ZStatusTone = "neutral" | "info" | "success" | "warning" | "danger";

export interface ZStatusBarProps {
  statusText?: string;
  tone?: ZStatusTone;
}

withDefaults(defineProps<ZStatusBarProps>(), {
  statusText: undefined,
  tone: "neutral",
});
</script>

<template>
  <footer class="zgy-statusbar" role="status" aria-live="polite">
    <div class="zgy-statusbar__group">
      <slot name="start">
        <span v-if="statusText" class="zgy-statusbar__item">
          <span class="zgy-statusbar__dot" :class="`zgy-statusbar__dot--${tone}`" aria-hidden="true" />
          <span>{{ statusText }}</span>
        </span>
      </slot>
    </div>
    <div v-if="$slots.center" class="zgy-statusbar__group zgy-statusbar__center">
      <slot name="center" />
    </div>
    <div class="zgy-statusbar__group zgy-statusbar__end">
      <slot name="end" />
    </div>
  </footer>
</template>

<style scoped>
.zgy-statusbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px var(--zgy-sp-md);
  min-height: 28px;
  padding: 4px var(--zgy-sp-lg);
  border-radius: var(--zgy-r-md);
  border: 1px solid var(--zgy-hairline);
  background: var(--zgy-status-bar-bg);
  color: var(--zgy-muted);
  font-size: var(--zgy-fs-caption);
  font-variant-numeric: tabular-nums;
}

.zgy-statusbar__group {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-statusbar__center {
  margin: 0 auto;
}

.zgy-statusbar__end {
  margin-left: auto;
}

.zgy-statusbar__item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-statusbar__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-statusbar__dot--info {
  background: var(--zgy-accent);
}

.zgy-statusbar__dot--success {
  background: var(--zgy-good);
}

.zgy-statusbar__dot--warning {
  background: var(--zgy-warn);
}

.zgy-statusbar__dot--danger {
  background: var(--zgy-danger);
}
</style>
