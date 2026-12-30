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
  highlighted?: boolean;
  active?: boolean;
  animated?: boolean;
  draft?: boolean;
  invalid?: boolean;
  arrow?: boolean;
  deletable?: boolean;
  label?: string;
}

const props = withDefaults(defineProps<ZGraphEdgeProps>(), {
  routing: "bezier",
  color: undefined,
  selected: false,
  highlighted: false,
  active: false,
  animated: false,
  draft: false,
  invalid: false,
  arrow: false,
  deletable: false,
  label: undefined,
});

const emit = defineEmits<{
  select: [id: string, event: MouseEvent];
  delete: [id: string, event: MouseEvent];
}>();

const hovered = ref(false);

const pathD = computed(() => {
  const { x1, y1, x2, y2 } = props;
  if (props.routing === "step") {
    const midX = (x1 + x2) / 2;
    return `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;
  }
  if (x2 < x1) {
    // Smooth outward backward loop when target lies left of source.
    const pull = Math.min(180, Math.max(72, Math.abs(x1 - x2) * 0.45 + 48));
    return `M ${x1} ${y1} C ${x1 + pull} ${y1}, ${x2 - pull} ${y2}, ${x2} ${y2}`;
  }
  const dx = Math.max(48, Math.abs(x2 - x1) * 0.5);
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
});

const midPoint = computed(() => ({
  x: (props.x1 + props.x2) / 2,
  y: (props.y1 + props.y2) / 2,
}));

const arrowPoints = computed(() => {
  const { x1, x2, y2 } = props;
  if (props.routing === "step" && x2 < x1) {
    return `${x2 + 8},${y2 - 4} ${x2 + 1},${y2} ${x2 + 8},${y2 + 4}`;
  }
  return `${x2 - 8},${y2 - 4} ${x2 - 1},${y2} ${x2 - 8},${y2 + 4}`;
});

const strokeColor = computed(() => {
  if (props.invalid) return "var(--zgy-danger)";
  if (props.draft) return "var(--zgy-accent-hover)";
  if (props.selected || props.highlighted) return "var(--zgy-accent-hover)";
  if (props.color) return props.color;
  return "var(--zgy-edge-default)";
});

const showDelete = computed(() => props.deletable && !props.draft && (props.selected || hovered.value));
</script>

<template>
  <g
    class="zgy-gedge"
    :class="{
      'zgy-gedge--selected': selected,
      'zgy-gedge--highlighted': highlighted,
      'zgy-gedge--hovered': hovered,
      'zgy-gedge--active': active || animated,
      'zgy-gedge--draft': draft,
      'zgy-gedge--invalid': invalid,
    }"
    :data-edge-id="id"
    @pointerenter="hovered = true"
    @pointerleave="hovered = false"
    @click.stop="emit('select', id, $event)"
  >
    <path
      v-if="!draft"
      class="zgy-gedge__hit"
      :d="pathD"
      fill="none"
      stroke="transparent"
      stroke-width="14"
    />
    <path
      class="zgy-gedge__line"
      :d="pathD"
      fill="none"
      :stroke="strokeColor"
      :stroke-width="selected || highlighted || hovered || draft ? 2.4 : 1.75"
      stroke-linecap="round"
    />
    <polygon
      v-if="arrow && !draft"
      class="zgy-gedge__arrow"
      :points="arrowPoints"
      :fill="strokeColor"
    />
    <g v-if="showDelete" :transform="`translate(${midPoint.x}, ${midPoint.y})`">
      <circle
        r="9"
        class="zgy-gedge__delete-bg"
        @click.stop="emit('delete', id, $event)"
      />
      <path
        d="M -3 -3 L 3 3 M 3 -3 L -3 3"
        class="zgy-gedge__delete-x"
        stroke-width="1.6"
        stroke-linecap="round"
        @click.stop="emit('delete', id, $event)"
      />
    </g>
    <g v-else-if="label" :transform="`translate(${midPoint.x}, ${midPoint.y})`">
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

.zgy-gedge__arrow {
  pointer-events: none;
}

.zgy-gedge--draft .zgy-gedge__line {
  stroke-dasharray: 5 5;
  opacity: 0.85;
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

.zgy-gedge__delete-bg {
  fill: var(--zgy-danger-bg);
  stroke: var(--zgy-danger);
  stroke-width: 1;
  cursor: pointer;
  pointer-events: all;
}

.zgy-gedge__delete-x {
  stroke: var(--zgy-danger);
  cursor: pointer;
  pointer-events: all;
}
</style>
