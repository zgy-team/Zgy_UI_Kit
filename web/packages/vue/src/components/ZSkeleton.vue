<script setup lang="ts">
import { computed } from "vue";

export interface ZSkeletonProps {
  variant?: "text" | "rect" | "circle";
  width?: string | number;
  height?: string | number;
  lines?: number;
  animated?: boolean;
}

const props = withDefaults(defineProps<ZSkeletonProps>(), {
  variant: "text",
  width: undefined,
  height: undefined,
  lines: 1,
  animated: true,
});

const toSize = (val?: string | number) =>
  val === undefined ? undefined : typeof val === "number" ? `${val}px` : val;

const shapeStyle = computed(() => ({
  width: toSize(props.width) ?? (props.variant === "circle" ? "32px" : "100%"),
  height:
    toSize(props.height) ??
    (props.variant === "circle" ? "32px" : props.variant === "rect" ? "64px" : "12px"),
}));
</script>

<template>
  <div v-if="variant === 'text' && lines > 1" class="zgy-skel-stack" aria-busy="true" aria-label="Loading">
    <span
      v-for="i in lines"
      :key="i"
      class="zgy-skel zgy-skel--text"
      :class="{ 'zgy-skel--animated': animated }"
      :style="{ width: i === lines ? '64%' : '100%', height: toSize(height) ?? '12px' }"
    />
  </div>
  <span
    v-else
    class="zgy-skel"
    :class="[`zgy-skel--${variant}`, { 'zgy-skel--animated': animated }]"
    :style="shapeStyle"
    aria-busy="true"
    aria-label="Loading"
  />
</template>

<style scoped>
.zgy-skel-stack {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.zgy-skel {
  position: relative;
  display: block;
  overflow: hidden;
  background: var(--zgy-control-bg);
  border-radius: var(--zgy-r-sm);
}

.zgy-skel--circle {
  border-radius: 50%;
}

.zgy-skel--rect {
  border-radius: var(--zgy-r-panel);
}

.zgy-skel--animated::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent 0%, rgba(255, 255, 255, 0.06) 50%, transparent 100%);
  transform: translateX(-100%);
  animation: zgy-skel-sweep 1.6s var(--zgy-ease-standard) infinite;
}

[data-zgy-motion="reduced"] .zgy-skel--animated::after,
[data-zgy-quality="minimal"] .zgy-skel--animated::after {
  animation: none;
  display: none;
}

@keyframes zgy-skel-sweep {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}
</style>
