<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import ZIcon from "../components/ZIcon.vue";
import type { ZGraphBounds } from "./geometry";

export interface ZGraphViewport {
  x: number;
  y: number;
  zoom: number;
}

export interface ZGraphCanvasProps {
  x?: number;
  y?: number;
  zoom?: number;
  minZoom?: number;
  maxZoom?: number;
  background?: "dots" | "grid" | "none";
  gridSize?: number;
  height?: number | string;
  showControls?: boolean;
  disabled?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZGraphCanvasProps>(), {
  x: 0,
  y: 0,
  zoom: 1,
  minZoom: 0.25,
  maxZoom: 2.5,
  background: "dots",
  gridSize: 24,
  height: 420,
  showControls: true,
  disabled: false,
  ariaLabel: "Node graph canvas",
});

const emit = defineEmits<{
  "update:x": [value: number];
  "update:y": [value: number];
  "update:zoom": [value: number];
  "viewport-change": [viewport: ZGraphViewport];
  "canvas-click": [event: MouseEvent];
  "fit-request": [];
}>();

const rootRef = ref<HTMLElement | null>(null);
const spaceHeld = ref(false);
const panning = ref(false);
let panStart: { pid: number; button: number; cx: number; cy: number; ox: number; oy: number } | null = null;
let panMoved = false;
let suppressClick = false;
let suppressClickTimer = 0;

const safeZoom = () => (Number.isFinite(props.zoom) && props.zoom > 0 ? props.zoom : 1);
const safeMinZoom = () => Math.max(0.05, Number.isFinite(props.minZoom) ? props.minZoom : 0.25);
const clampZoom = (z: number) => {
  const minZ = safeMinZoom();
  const maxZ = Math.max(minZ, Number.isFinite(props.maxZoom) ? props.maxZoom : 2.5);
  const val = Number.isFinite(z) ? z : 1;
  return Math.max(minZ, Math.min(maxZ, Number(val.toFixed(3))));
};

const commitViewport = (nx: number, ny: number, nz: number) => {
  const rx = Math.round(nx * 100) / 100;
  const ry = Math.round(ny * 100) / 100;
  const rz = clampZoom(nz);
  emit("update:x", rx);
  emit("update:y", ry);
  emit("update:zoom", rz);
  emit("viewport-change", { x: rx, y: ry, zoom: rz });
};

const clientToCanvas = (clientX: number, clientY: number) => {
  const z = safeZoom();
  const r = rootRef.value?.getBoundingClientRect();
  const lx = r ? clientX - r.left : clientX;
  const ly = r ? clientY - r.top : clientY;
  return {
    x: (lx - props.x) / z,
    y: (ly - props.y) / z,
  };
};

const zoomAround = (nextZoom: number, pivotLocalX: number, pivotLocalY: number) => {
  const curZ = safeZoom();
  const clamped = clampZoom(nextZoom);
  if (clamped === props.zoom && curZ === props.zoom) return;
  const wx = (pivotLocalX - props.x) / curZ;
  const wy = (pivotLocalY - props.y) / curZ;
  commitViewport(pivotLocalX - wx * clamped, pivotLocalY - wy * clamped, clamped);
};

const zoomIn = () => {
  const el = rootRef.value;
  zoomAround(safeZoom() * 1.2, el ? el.clientWidth / 2 : 0, el ? el.clientHeight / 2 : 0);
};

const zoomOut = () => {
  const el = rootRef.value;
  zoomAround(safeZoom() / 1.2, el ? el.clientWidth / 2 : 0, el ? el.clientHeight / 2 : 0);
};

const resetView = () => commitViewport(0, 0, 1);

const fitToBounds = (bounds: ZGraphBounds, padding = 40) => {
  const el = rootRef.value;
  const cw = el?.clientWidth || 760;
  const ch = el?.clientHeight || 420;
  const bw = Math.max(1, bounds.maxX - bounds.minX);
  const bh = Math.max(1, bounds.maxY - bounds.minY);
  const availW = Math.max(40, cw - padding * 2);
  const availH = Math.max(40, ch - padding * 2);
  const targetZoom = clampZoom(Math.min(availW / bw, availH / bh, 1.25));
  const cx = (bounds.minX + bounds.maxX) / 2;
  const cy = (bounds.minY + bounds.maxY) / 2;
  commitViewport(cw / 2 - cx * targetZoom, ch / 2 - cy * targetZoom, targetZoom);
};

const centerOn = (canvasX: number, canvasY: number, targetZoom?: number) => {
  const el = rootRef.value;
  const cw = el?.clientWidth || 760;
  const ch = el?.clientHeight || 420;
  const nextZoom = targetZoom !== undefined ? clampZoom(targetZoom) : safeZoom();
  commitViewport(cw / 2 - canvasX * nextZoom, ch / 2 - canvasY * nextZoom, nextZoom);
};

const onWheel = (e: WheelEvent) => {
  if (props.disabled) return;
  if (e.deltaY === 0) return;
  e.preventDefault();
  const r = rootRef.value?.getBoundingClientRect();
  const lx = r ? e.clientX - r.left : e.clientX;
  const ly = r ? e.clientY - r.top : e.clientY;
  const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
  zoomAround(safeZoom() * factor, lx, ly);
};

const clearSuppressClick = () => {
  suppressClick = false;
  if (suppressClickTimer) {
    clearTimeout(suppressClickTimer);
    suppressClickTimer = 0;
  }
};

const onPointerDown = (e: PointerEvent) => {
  if (props.disabled) return;
  const wantsPan = e.button === 1 || (e.button === 0 && spaceHeld.value);
  if (!wantsPan) return;
  e.preventDefault();
  panning.value = true;
  panMoved = false;
  panStart = { pid: e.pointerId, button: e.button, cx: e.clientX, cy: e.clientY, ox: props.x, oy: props.y };
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onPointerMove = (e: PointerEvent) => {
  if (!panStart || panStart.pid !== e.pointerId) return;
  const dx = e.clientX - panStart.cx;
  const dy = e.clientY - panStart.cy;
  if (Math.abs(dx) >= 2 || Math.abs(dy) >= 2) panMoved = true;
  commitViewport(panStart.ox + dx, panStart.oy + dy, safeZoom());
};

const endPan = (e: PointerEvent) => {
  if (!panStart || panStart.pid !== e.pointerId) return;
  const el = e.currentTarget as HTMLElement | null;
  if (el?.hasPointerCapture?.(e.pointerId)) {
    el.releasePointerCapture(e.pointerId);
  }
  const wasPrimaryMoved = panStart.button === 0 && e.type !== "pointercancel" && e.type !== "lostpointercapture" && panMoved;
  panStart = null;
  panMoved = false;
  panning.value = false;
  if (wasPrimaryMoved) {
    suppressClick = true;
    if (suppressClickTimer) clearTimeout(suppressClickTimer);
    suppressClickTimer = window.setTimeout(clearSuppressClick, 0);
  }
};

const onClick = (e: MouseEvent) => {
  if (suppressClick) {
    clearSuppressClick();
    return;
  }
  const target = e.target as HTMLElement | null;
  if (target === rootRef.value || target?.classList.contains("zgy-gcanvas__stage") || target?.classList.contains("zgy-gcanvas__svg")) {
    emit("canvas-click", e);
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled || e.defaultPrevented) return;
  const root = rootRef.value;
  if (!root) return;
  const active = document.activeElement;
  if (active !== root && !root.contains(active)) return;
  if (
    e.target instanceof HTMLInputElement ||
    e.target instanceof HTMLTextAreaElement ||
    e.target instanceof HTMLButtonElement ||
    e.target instanceof HTMLSelectElement ||
    (e.target as HTMLElement | null)?.isContentEditable
  ) {
    return;
  }
  if (e.code === "Space") {
    e.preventDefault();
    spaceHeld.value = true;
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key.toLowerCase() === "f") {
    e.preventDefault();
    emit("fit-request");
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey && (e.key === "+" || e.key === "=")) {
    e.preventDefault();
    zoomIn();
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key === "-") {
    e.preventDefault();
    zoomOut();
  } else if ((e.ctrlKey || e.metaKey) && e.key === "0") {
    e.preventDefault();
    resetView();
  }
};

const onKeyUp = (e: KeyboardEvent) => {
  if (e.code === "Space") spaceHeld.value = false;
};

const onWindowBlur = () => {
  spaceHeld.value = false;
};

onMounted(() => {
  if (typeof window !== "undefined") {
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onWindowBlur);
  }
});

onBeforeUnmount(() => {
  clearSuppressClick();
  if (typeof window !== "undefined") {
    window.removeEventListener("keydown", onKeyDown);
    window.removeEventListener("keyup", onKeyUp);
    window.removeEventListener("blur", onWindowBlur);
  }
});

const containerStyle = computed(() => {
  const h = typeof props.height === "number" ? `${props.height}px` : props.height;
  const step = Math.max(8, props.gridSize * safeZoom());
  return {
    height: h,
    backgroundSize: `${step}px ${step}px`,
    backgroundPosition: `${props.x}px ${props.y}px`,
  };
});

const stageStyle = computed(() => ({
  transform: `translate(${props.x}px, ${props.y}px) scale(${safeZoom()})`,
}));

defineExpose({ zoomIn, zoomOut, resetView, fitToBounds, centerOn, clientToCanvas });
</script>

<template>
  <div
    ref="rootRef"
    class="zgy-gcanvas"
    :class="[
      `zgy-gcanvas--${background}`,
      {
        'zgy-gcanvas--panning': panning,
        'zgy-gcanvas--space': spaceHeld && !panning,
        'zgy-gcanvas--disabled': disabled,
      },
    ]"
    :style="containerStyle"
    role="region"
    :aria-label="ariaLabel"
    tabindex="0"
    @wheel="onWheel"
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerup="endPan"
    @pointercancel="endPan"
    @lostpointercapture="endPan"
    @click="onClick"
  >
    <div class="zgy-gcanvas__stage" :style="stageStyle">
      <slot />
    </div>

    <div class="zgy-gcanvas__overlay">
      <slot name="overlay" />
    </div>

    <div v-if="showControls" class="zgy-gcanvas__hud" @pointerdown.stop @click.stop>
      <button type="button" class="zgy-gcanvas__hud-btn" aria-label="Zoom out" :disabled="disabled || zoom <= minZoom" @click="zoomOut">
        <ZIcon name="minus" :size="12" />
      </button>
      <button type="button" class="zgy-gcanvas__hud-readout" aria-label="Reset zoom" :disabled="disabled" @click="resetView">
        {{ Math.round(zoom * 100) }}%
      </button>
      <button type="button" class="zgy-gcanvas__hud-btn" aria-label="Zoom in" :disabled="disabled || zoom >= maxZoom" @click="zoomIn">
        <ZIcon name="plus" :size="12" />
      </button>
      <button type="button" class="zgy-gcanvas__hud-fit" aria-label="Fit view" :disabled="disabled" @click="emit('fit-request')">
        Fit
      </button>
    </div>
  </div>
</template>

<style scoped>
.zgy-gcanvas {
  position: relative;
  width: 100%;
  overflow: hidden;
  border-radius: var(--zgy-r-panel);
  border: 1px solid var(--zgy-soft-border);
  background-color: var(--zgy-base);
  user-select: none;
  touch-action: none;
  outline: none;
}

.zgy-gcanvas--dots {
  background-image: radial-gradient(circle, var(--zgy-soft-border) 1.2px, transparent 1.2px);
}

.zgy-gcanvas--grid {
  background-image:
    linear-gradient(var(--zgy-hairline) 1px, transparent 1px),
    linear-gradient(90deg, var(--zgy-hairline) 1px, transparent 1px);
}

.zgy-gcanvas--space {
  cursor: grab;
}

.zgy-gcanvas--panning {
  cursor: grabbing;
}

.zgy-gcanvas__stage {
  position: absolute;
  inset: 0;
  transform-origin: 0 0;
}

.zgy-gcanvas__overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.zgy-gcanvas__hud {
  position: absolute;
  left: 12px;
  bottom: 12px;
  z-index: 6;
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border-radius: var(--zgy-r-pill);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-overlay-bg);
  box-shadow: var(--zgy-shadow-surface);
}

.zgy-gcanvas__hud-btn,
.zgy-gcanvas__hud-readout,
.zgy-gcanvas__hud-fit {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 24px;
  border: 0;
  border-radius: var(--zgy-r-pill);
  background: transparent;
  color: var(--zgy-text);
  font-family: var(--zgy-font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
}

.zgy-gcanvas__hud-btn {
  width: 24px;
  padding: 0;
}

.zgy-gcanvas__hud-readout {
  min-width: 44px;
  padding: 0 6px;
}

.zgy-gcanvas__hud-fit {
  padding: 0 8px;
  border-left: 1px solid var(--zgy-hairline);
}

.zgy-gcanvas__hud-btn:hover:not(:disabled),
.zgy-gcanvas__hud-readout:hover:not(:disabled),
.zgy-gcanvas__hud-fit:hover:not(:disabled) {
  background: var(--zgy-control-hover);
}

.zgy-gcanvas__hud-btn:disabled,
.zgy-gcanvas__hud-readout:disabled,
.zgy-gcanvas__hud-fit:disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}
</style>
