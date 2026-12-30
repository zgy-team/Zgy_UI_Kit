<script setup lang="ts">
import { computed, ref } from "vue";
import { computeViewportRect } from "./geometry";

export interface ZGraphMinimapNode {
  id: string;
  x: number;
  y: number;
  width?: number;
  height?: number;
  selected?: boolean;
  color?: string;
}

export interface ZGraphMinimapViewport {
  x: number;
  y: number;
  width: number;
  height: number;
  zoom: number;
}

export interface ZGraphMinimapProps {
  nodes: ZGraphMinimapNode[];
  viewport: ZGraphMinimapViewport;
  width?: number;
  height?: number;
}

const props = withDefaults(defineProps<ZGraphMinimapProps>(), {
  width: 168,
  height: 108,
});

const emit = defineEmits<{
  navigate: [canvasX: number, canvasY: number];
}>();

const svgRef = ref<SVGSVGElement | null>(null);
const dragging = ref(false);
let activePid: number | null = null;

const vpWorld = computed(() => {
  const rect = computeViewportRect(
    props.viewport.x,
    props.viewport.y,
    props.viewport.width,
    props.viewport.height,
    props.viewport.zoom,
  );
  return { x: rect.x, y: rect.y, w: rect.width, h: rect.height };
});

const bounds = computed(() => {
  let minX = vpWorld.value.x;
  let minY = vpWorld.value.y;
  let maxX = vpWorld.value.x + vpWorld.value.w;
  let maxY = vpWorld.value.y + vpWorld.value.h;

  for (const n of props.nodes) {
    const nw = n.width ?? 180;
    const nh = n.height ?? 90;
    if (n.x < minX) minX = n.x;
    if (n.y < minY) minY = n.y;
    if (n.x + nw > maxX) maxX = n.x + nw;
    if (n.y + nh > maxY) maxY = n.y + nh;
  }

  const pad = 48;
  const w = Math.max(100, maxX - minX + pad * 2);
  const h = Math.max(60, maxY - minY + pad * 2);
  return { minX: minX - pad, minY: minY - pad, w, h };
});

const emitAtClient = (clientX: number, clientY: number) => {
  const el = svgRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  const b = bounds.value;
  if (r.width <= 0 || r.height <= 0 || b.w <= 0 || b.h <= 0) return;
  const scale = Math.min(r.width / b.w, r.height / b.h);
  const renderedW = b.w * scale;
  const renderedH = b.h * scale;
  const offsetX = (r.width - renderedW) / 2;
  const offsetY = (r.height - renderedH) / 2;
  const rx = Math.max(0, Math.min(1, (clientX - r.left - offsetX) / renderedW));
  const ry = Math.max(0, Math.min(1, (clientY - r.top - offsetY) / renderedH));
  emit(
    "navigate",
    Math.round(b.minX + rx * b.w),
    Math.round(b.minY + ry * b.h),
  );
};

const onDown = (e: PointerEvent) => {
  if (e.button !== 0) return;
  e.stopPropagation();
  dragging.value = true;
  activePid = e.pointerId;
  (e.currentTarget as Element)?.setPointerCapture?.(e.pointerId);
  emitAtClient(e.clientX, e.clientY);
};

const onMove = (e: PointerEvent) => {
  if (!dragging.value || activePid !== e.pointerId) return;
  emitAtClient(e.clientX, e.clientY);
};

const onUp = (e: PointerEvent) => {
  if (activePid !== null && activePid !== e.pointerId) return;
  const el = e.currentTarget as Element | null;
  if (activePid !== null && el?.hasPointerCapture?.(activePid)) {
    try {
      el.releasePointerCapture(activePid);
    } catch {
      // Capture may already have been released.
    }
  }
  activePid = null;
  dragging.value = false;
};
</script>

<template>
  <div
    class="zgy-gminimap"
    :style="{ width: `${width}px`, height: `${height}px` }"
    @pointerdown.stop
    @click.stop
  >
    <svg
      ref="svgRef"
      class="zgy-gminimap__svg"
      :viewBox="`${bounds.minX} ${bounds.minY} ${bounds.w} ${bounds.h}`"
      preserveAspectRatio="xMidYMid meet"
      role="img"
      aria-label="Graph minimap"
      @pointerdown="onDown"
      @pointermove="onMove"
      @pointerup="onUp"
      @pointercancel="onUp"
      @lostpointercapture="onUp"
    >
      <rect
        v-for="node in nodes"
        :key="node.id"
        class="zgy-gminimap__node"
        :class="{ 'zgy-gminimap__node--selected': node.selected }"
        :x="node.x"
        :y="node.y"
        :width="node.width ?? 180"
        :height="node.height ?? 90"
        rx="10"
        :fill="node.color || undefined"
      />
      <rect
        class="zgy-gminimap__vp"
        :x="vpWorld.x"
        :y="vpWorld.y"
        :width="vpWorld.w"
        :height="vpWorld.h"
        rx="8"
      />
    </svg>
  </div>
</template>

<style scoped>
.zgy-gminimap {
  position: absolute;
  right: 12px;
  bottom: 12px;
  z-index: 6;
  pointer-events: auto;
  overflow: hidden;
  border-radius: var(--zgy-r-panel);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-overlay-bg);
  box-shadow: var(--zgy-shadow-surface);
}

.zgy-gminimap__svg {
  width: 100%;
  height: 100%;
  display: block;
  cursor: crosshair;
}

.zgy-gminimap__node {
  fill: var(--zgy-muted);
  fill-opacity: 0.48;
  stroke: var(--zgy-soft-border);
  stroke-width: 2;
}

.zgy-gminimap__node--selected {
  fill: var(--zgy-accent);
  fill-opacity: 0.82;
}

.zgy-gminimap__vp {
  fill: var(--zgy-focus-ring);
  stroke: var(--zgy-accent);
  stroke-width: 3;
}
</style>
