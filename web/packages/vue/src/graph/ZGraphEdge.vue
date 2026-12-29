<script setup lang="ts">
import { computed, ref } from "vue";

export interface ZGraphEdgeProps {
  id: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  routing?: "bezier" | "step";
  color?: string;
  selected?: boolean;
  active?: boolean;
  invalid?: boolean;
  label?: string;
}

const props = withDefaults(defineProps<ZGraphEdgeProps>(), {
  routing: "bezier",
  color: undefined,
  selected: false,
  active: false,
  invalid: false,
  label: undefined,
});

const emit = defineEmits<{
  select: [id: string, event: MouseEvent];
}>();

const hovered = ref(false);

const pathD = computed(() => {
  const { x1, y1, x2, y2 } = props;
  if (props.routing === "step") {
    const midX = (x1 + x2) / 2;
    return `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;
  }
  const dx = Math.max(48, Math.abs(x2 - x1) * 0.5);
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
});

const midPoint = computed(() => ({
  x: (props.x1 + props.x2) / 2,
  y: (props.y1 + props.y2) / 2,
}));

const strokeColor = computed(() => {
  if (props.invalid) return "var(--zgy-danger)";
  if (props.selected) return "var(--zgy-accent-hover)";
  if (props.color) return props.color;
  return "var(--zgy-edge-default)";
});
</script>

<template>
  <g
    class="zgy-gedge"
    :class="{
      'zgy-gedge--selected': selected,
      'zgy-gedge--hovered': hovered,
      'zgy-gedge--active': active,
      'zgy-gedge--invalid': invalid,
    }"
    :data-edge-id="id"
    @pointerenter="hovered = true"
    @pointerleave="hovered = false"
    @click.stop="emit('select', id, $event)"
  >
    <path class="zgy-gedge__hit" :d="pathD" fill="none" stroke="transparent" stroke-width="14" />
    <path
      class="zgy-gedge__line"
      :d="pathD"
      fill="none"
      :stroke="strokeColor"
      :stroke-width="selected || hovered ? 2.4 : 1.75"
      stroke-linecap="round"
    />
    <g v-if="label" :transform="`translate(${midPoint.x}, ${midPoint.y})`">
      <rect x="-32" y="-10" width="64" height="20" rx="6" class="zgy-gedge__label-bg" />
      <text class="zgy-gedge__label-text" text-anchor="middle" dominant-baseline="central">
        {{ label }}
      </text>
    </g>
  </g>
</template>

<style scoped>
.zgy-gedge__hit {
  pointer-events: stroke;
  cursor: pointer;
}

.zgy-gedge__line {
  pointer-events: none;
  transition: stroke var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-gedge--active .zgy-gedge__line {
  stroke-dasharray: 6 5;
  animation: zgy-edge-flow 1.2s linear infinite;
}

[data-zgy-motion="reduced"] .zgy-gedge--active .zgy-gedge__line,
[data-zgy-quality="minimal"] .zgy-gedge--active .zgy-gedge__line {
  animation: none;
}

@keyframes zgy-edge-flow {
  from { stroke-dashoffset: 22; }
  to { stroke-dashoffset: 0; }
}

.zgy-gedge__label-bg {
  fill: var(--zgy-surface);
  stroke: var(--zgy-soft-border);
  stroke-width: 1;
}

.zgy-gedge__label-text {
  fill: var(--zgy-muted);
  font-family: var(--zgy-font-ui);
  font-size: 10px;
}
</style>
