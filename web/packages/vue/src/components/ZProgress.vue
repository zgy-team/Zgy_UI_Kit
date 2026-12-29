<script setup lang="ts">
import { computed } from "vue";

export type ZProgressTone = "accent" | "success" | "warning" | "danger";

export interface ZProgressProps {
  value?: number;
  max?: number;
  indeterminate?: boolean;
  tone?: ZProgressTone;
  size?: "sm" | "md";
  showLabel?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZProgressProps>(), {
  value: 0,
  max: 100,
  indeterminate: false,
  tone: "accent",
  size: "md",
  showLabel: false,
  ariaLabel: "Progress",
});

const ratio = computed(() => {
  if (props.max <= 0) return 0;
  return Math.max(0, Math.min(1, props.value / props.max));
});

const percent = computed(() => Math.round(ratio.value * 100));
</script>

<template>
  <div class="zgy-progress" :class="`zgy-progress--${size}`">
    <div
      class="zgy-progress__track"
      role="progressbar"
      :aria-label="ariaLabel"
      :aria-valuemin="0"
      :aria-valuemax="max"
      :aria-valuenow="indeterminate ? undefined : value"
    >
      <div
        class="zgy-progress__fill"
        :class="[
          `zgy-progress__fill--${tone}`,
          { 'zgy-progress__fill--indeterminate': indeterminate },
        ]"
        :style="indeterminate ? undefined : { transform: `scaleX(${ratio})` }"
      />
    </div>
    <span v-if="showLabel && !indeterminate" class="zgy-progress__label">
      {{ percent }}%
    </span>
  </div>
</template>

<style scoped>
.zgy-progress {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  width: 100%;
}

.zgy-progress__track {
  position: relative;
  flex: 1 1 auto;
  height: 8px;
  border-radius: var(--zgy-r-bar);
  background: var(--zgy-input);
  border: 1px solid var(--zgy-soft-border);
  overflow: hidden;
}

.zgy-progress--sm .zgy-progress__track {
  height: 5px;
}

.zgy-progress__fill {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  transform-origin: left center;
  transition: transform var(--zgy-dur-progress) var(--zgy-ease-standard);
}

.zgy-progress__fill--accent {
  background: linear-gradient(90deg, var(--zgy-progress-start), var(--zgy-progress-end));
}

.zgy-progress__fill--success {
  background: var(--zgy-good);
}

.zgy-progress__fill--warning {
  background: var(--zgy-warn);
}

.zgy-progress__fill--danger {
  background: var(--zgy-danger);
}

.zgy-progress__fill--indeterminate {
  width: 36%;
  animation: zgy-indeterminate 1.4s var(--zgy-ease-standard) infinite;
}

[data-zgy-motion="reduced"] .zgy-progress__fill--indeterminate,
[data-zgy-quality="minimal"] .zgy-progress__fill--indeterminate {
  width: 100%;
  opacity: 0.65;
  animation: none;
}

@keyframes zgy-indeterminate {
  0% {
    transform: translateX(-110%);
  }
  100% {
    transform: translateX(310%);
  }
}

.zgy-progress__label {
  min-width: 34px;
  text-align: right;
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}
</style>
