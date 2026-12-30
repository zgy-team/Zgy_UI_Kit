<script setup lang="ts">
import { computed } from "vue";

export type ZGraphGroupTone = "neutral" | "info" | "success" | "warning" | "danger";

export interface ZGraphGroupProps {
  id: string;
  title: string;
  x: number;
  y: number;
  width?: number;
  height?: number;
  scale?: number;
  minWidth?: number;
  minHeight?: number;
  tone?: ZGraphGroupTone;
  selected?: boolean;
  draggable?: boolean;
  resizable?: boolean;
  disabled?: boolean;
}

const props = withDefaults(defineProps<ZGraphGroupProps>(), {
  width: 320,
  height: 200,
  scale: 1,
  minWidth: 160,
  minHeight: 100,
  tone: "neutral",
  selected: false,
  draggable: true,
  resizable: true,
  disabled: false,
});

const emit = defineEmits<{
  select: [id: string];
  move: [id: string, x: number, y: number];
  resize: [id: string, width: number, height: number];
  "drag-start": [id: string];
  "drag-end": [id: string];
}>();

let dragState: { pid: number; cx: number; cy: number; ox: number; oy: number; started: boolean } | null = null;
let resizeState: { pid: number; cx: number; cy: number; ow: number; oh: number } | null = null;

const releasePointer = (e: PointerEvent) => {
  const el = e.currentTarget as HTMLElement | null;
  if (el?.hasPointerCapture?.(e.pointerId)) {
    try {
      el.releasePointerCapture(e.pointerId);
    } catch {
      // Capture may already have been released.
    }
  }
};

const onHeaderClick = () => {
  if (!props.disabled && !props.draggable) emit("select", props.id);
};

const onHeaderDown = (e: PointerEvent) => {
  if (props.disabled || !props.draggable || e.button !== 0) return;
  e.stopPropagation();
  dragState = { pid: e.pointerId, cx: e.clientX, cy: e.clientY, ox: props.x, oy: props.y, started: false };
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onHeaderMove = (e: PointerEvent) => {
  if (!dragState || dragState.pid !== e.pointerId) return;
  const safeScale = props.scale > 0 ? props.scale : 1;
  const dx = (e.clientX - dragState.cx) / safeScale;
  const dy = (e.clientY - dragState.cy) / safeScale;
  if (!dragState.started && (Math.abs(e.clientX - dragState.cx) >= 2 || Math.abs(e.clientY - dragState.cy) >= 2)) {
    dragState.started = true;
    emit("drag-start", props.id);
  }
  if (dragState.started) {
    emit("move", props.id, Math.round(dragState.ox + dx), Math.round(dragState.oy + dy));
  }
};

const onHeaderUp = (e: PointerEvent) => {
  if (!dragState || dragState.pid !== e.pointerId) return;
  releasePointer(e);
  if (dragState.started) emit("drag-end", props.id);
  else if (e.type !== "pointercancel" && e.type !== "lostpointercapture") emit("select", props.id);
  dragState = null;
};

const onResizeDown = (e: PointerEvent) => {
  if (props.disabled || !props.resizable || e.button !== 0) return;
  e.stopPropagation();
  resizeState = { pid: e.pointerId, cx: e.clientX, cy: e.clientY, ow: props.width, oh: props.height };
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onResizeMove = (e: PointerEvent) => {
  if (!resizeState || resizeState.pid !== e.pointerId) return;
  const safeScale = props.scale > 0 ? props.scale : 1;
  const nw = Math.max(props.minWidth, Math.round(resizeState.ow + (e.clientX - resizeState.cx) / safeScale));
  const nh = Math.max(props.minHeight, Math.round(resizeState.oh + (e.clientY - resizeState.cy) / safeScale));
  emit("resize", props.id, nw, nh);
};

const onResizeUp = (e: PointerEvent) => {
  if (!resizeState || resizeState.pid !== e.pointerId) return;
  releasePointer(e);
  resizeState = null;
};

const groupStyle = computed(() => ({
  transform: `translate(${props.x}px, ${props.y}px)`,
  width: `${props.width}px`,
  height: `${props.height}px`,
}));
</script>

<template>
  <section
    class="zgy-ggroup"
    :class="[
      `zgy-ggroup--${tone}`,
      {
        'zgy-ggroup--selected': selected,
        'zgy-ggroup--disabled': disabled,
      },
    ]"
    :style="groupStyle"
    :data-group-id="id"
  >
    <header
      class="zgy-ggroup__header"
      @pointerdown="onHeaderDown"
      @pointermove="onHeaderMove"
      @pointerup="onHeaderUp"
      @pointercancel="onHeaderUp"
      @lostpointercapture="onHeaderUp"
      @click="onHeaderClick"
    >
      <span class="zgy-ggroup__dot" aria-hidden="true" />
      <span class="zgy-ggroup__title">{{ title }}</span>
    </header>
    <div class="zgy-ggroup__body">
      <slot />
    </div>
    <button
      v-if="resizable && !disabled"
      type="button"
      class="zgy-ggroup__resize"
      aria-label="Resize group"
      @pointerdown="onResizeDown"
      @pointermove="onResizeMove"
      @pointerup="onResizeUp"
      @pointercancel="onResizeUp"
      @lostpointercapture="onResizeUp"
    />
  </section>
</template>

<style scoped>
.zgy-ggroup {
  position: absolute;
  top: 0;
  left: 0;
  z-index: 0;
  display: flex;
  flex-direction: column;
  border-radius: var(--zgy-r-surface);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-glass-surface);
  --zgy-ggroup-accent: var(--zgy-muted);
}

.zgy-ggroup--info { --zgy-ggroup-accent: var(--zgy-accent); }
.zgy-ggroup--success { --zgy-ggroup-accent: var(--zgy-good); }
.zgy-ggroup--warning { --zgy-ggroup-accent: var(--zgy-warn); }
.zgy-ggroup--danger { --zgy-ggroup-accent: var(--zgy-danger); }

.zgy-ggroup--selected {
  border-color: var(--zgy-accent);
  box-shadow: 0 0 0 2px var(--zgy-focus-ring);
}

.zgy-ggroup--disabled {
  opacity: 0.65;
}

.zgy-ggroup__header {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 7px 12px;
  border-bottom: 1px solid var(--zgy-hairline);
  cursor: grab;
  user-select: none;
}

.zgy-ggroup__header:active {
  cursor: grabbing;
}

.zgy-ggroup__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--zgy-ggroup-accent);
  flex-shrink: 0;
}

.zgy-ggroup__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-ggroup__body {
  flex: 1 1 auto;
  pointer-events: none;
}

.zgy-ggroup__resize {
  position: absolute;
  right: 4px;
  bottom: 4px;
  width: 14px;
  height: 14px;
  padding: 0;
  border: 0;
  border-right: 2px solid var(--zgy-border);
  border-bottom: 2px solid var(--zgy-border);
  border-radius: 0 0 4px 0;
  background: transparent;
  cursor: nwse-resize;
}

.zgy-ggroup__resize:hover {
  border-color: var(--zgy-accent);
}
</style>
