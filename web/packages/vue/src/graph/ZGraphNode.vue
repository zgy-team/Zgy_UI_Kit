<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "../components/ZIcon.vue";

export type ZGraphNodeStatus = "idle" | "running" | "success" | "warning" | "error";

export interface ZGraphNodeProps {
  id: string;
  title: string;
  subtitle?: string;
  category?: string;
  x?: number;
  y?: number;
  width?: number;
  scale?: number;
  accent?: string;
  icon?: ZgyIconName;
  status?: ZGraphNodeStatus;
  selected?: boolean;
  active?: boolean;
  disabled?: boolean;
  bypassed?: boolean;
  locked?: boolean;
  collapsible?: boolean;
  collapsed?: boolean;
  draggable?: boolean;
}

const props = withDefaults(defineProps<ZGraphNodeProps>(), {
  subtitle: undefined,
  category: undefined,
  x: 0,
  y: 0,
  width: 220,
  scale: 1,
  accent: undefined,
  icon: "node",
  status: "idle",
  selected: false,
  active: false,
  disabled: false,
  bypassed: false,
  locked: false,
  collapsible: false,
  collapsed: false,
  draggable: true,
});

const emit = defineEmits<{
  select: [id: string, event: MouseEvent | KeyboardEvent];
  "drag-start": [id: string, event: PointerEvent];
  drag: [id: string, delta: { dx: number; dy: number }, event: PointerEvent];
  "drag-end": [id: string, event: PointerEvent];
  "update:collapsed": [value: boolean];
}>();

const dragging = ref(false);
let activePointerId: number | null = null;
let startX = 0;
let startY = 0;
let lastX = 0;
let lastY = 0;
let dragEmitted = false;
let suppressNextClick = false;
let suppressClickTimer = 0;

const style = computed(() => ({
  width: `${props.width}px`,
  transform: `translate(${props.x}px, ${props.y}px)`,
  ...(props.accent ? { "--zgy-node-accent": props.accent } : {}),
}));

const onHeaderPointerDown = (e: PointerEvent) => {
  if (!props.draggable || props.locked || props.disabled || e.button !== 0) return;
  const target = e.target as HTMLElement | null;
  if (target?.closest("button")) return;
  e.stopPropagation();
  dragging.value = true;
  activePointerId = e.pointerId;
  dragEmitted = false;
  startX = lastX = e.clientX;
  lastY = e.clientY;
  startY = e.clientY;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onHeaderPointerMove = (e: PointerEvent) => {
  if (!dragging.value || activePointerId !== e.pointerId) return;
  const safeScale = props.scale > 0 ? props.scale : 1;
  if (!dragEmitted) {
    const totalMoved = Math.abs(e.clientX - startX) + Math.abs(e.clientY - startY);
    if (totalMoved < 2) return;
    dragEmitted = true;
    emit("drag-start", props.id, e);
  }
  const dx = (e.clientX - lastX) / safeScale;
  const dy = (e.clientY - lastY) / safeScale;
  if (dx === 0 && dy === 0) return;
  lastX = e.clientX;
  lastY = e.clientY;
  emit("drag", props.id, { dx, dy }, e);
};

const clearSuppressClick = () => {
  suppressNextClick = false;
  if (suppressClickTimer) {
    clearTimeout(suppressClickTimer);
    suppressClickTimer = 0;
  }
};

onBeforeUnmount(() => {
  clearSuppressClick();
});

const onHeaderPointerUp = (e: PointerEvent) => {
  if (!dragging.value || activePointerId !== e.pointerId) return;
  dragging.value = false;
  activePointerId = null;
  const el = e.currentTarget as HTMLElement | null;
  if (el?.hasPointerCapture?.(e.pointerId)) {
    try {
      el.releasePointerCapture(e.pointerId);
    } catch {
      // Capture may already have been released implicitly.
    }
  }
  if (dragEmitted) {
    dragEmitted = false;
    if (e.type !== "pointercancel" && e.type !== "lostpointercapture") {
      suppressNextClick = true;
      if (suppressClickTimer) clearTimeout(suppressClickTimer);
      suppressClickTimer = window.setTimeout(clearSuppressClick, 0);
    }
    emit("drag-end", props.id, e);
  }
};

const onNodeClick = (e: MouseEvent) => {
  if (suppressNextClick) {
    clearSuppressClick();
    return;
  }
  if (props.disabled) return;
  emit("select", props.id, e);
};

const onKeyDown = (e: KeyboardEvent) => {
  if (e.target !== e.currentTarget || props.disabled) return;
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    e.stopPropagation();
    emit("select", props.id, e);
  }
};
</script>

<template>
  <article
    class="zgy-gnode"
    :class="{
      'zgy-gnode--selected': selected,
      'zgy-gnode--active': active,
      'zgy-gnode--disabled': disabled,
      'zgy-gnode--bypassed': bypassed,
      'zgy-gnode--locked': locked,
      'zgy-gnode--dragging': dragging,
    }"
    :style="style"
    :tabindex="disabled ? -1 : 0"
    :aria-selected="selected ? 'true' : 'false'"
    :aria-disabled="disabled ? 'true' : undefined"
    :data-node-id="id"
    @click.stop="onNodeClick"
    @keydown="onKeyDown"
  >
    <div class="zgy-gnode__accent" aria-hidden="true" />
    <header
      class="zgy-gnode__header"
      @pointerdown="onHeaderPointerDown"
      @pointermove="onHeaderPointerMove"
      @pointerup="onHeaderPointerUp"
      @pointercancel="onHeaderPointerUp"
      @lostpointercapture="onHeaderPointerUp"
    >
      <ZIcon v-if="icon" :name="icon" :size="14" class="zgy-gnode__icon" />
      <div class="zgy-gnode__titles">
        <div class="zgy-gnode__title">{{ title }}</div>
        <div v-if="subtitle || category" class="zgy-gnode__subtitle">{{ subtitle || category }}</div>
      </div>
      <slot name="actions" />
      <span
        v-if="status !== 'idle'"
        class="zgy-gnode__status"
        :class="`zgy-gnode__status--${status}`"
        :aria-label="status"
      />
      <button
        v-if="collapsible"
        type="button"
        class="zgy-gnode__collapse"
        :aria-label="collapsed ? 'Expand node' : 'Collapse node'"
        :aria-expanded="!collapsed ? 'true' : 'false'"
        @click.stop="emit('update:collapsed', !collapsed)"
      >
        <ZIcon :name="collapsed ? 'chevron-right' : 'chevron-down'" :size="12" />
      </button>
    </header>
    <div v-show="!collapsed" class="zgy-gnode__content">
      <div v-if="$slots.inputs || $slots.outputs" class="zgy-gnode__ports">
        <div class="zgy-gnode__port-col zgy-gnode__port-col--in">
          <slot name="inputs" />
        </div>
        <div class="zgy-gnode__port-col zgy-gnode__port-col--out">
          <slot name="outputs" />
        </div>
      </div>
      <div v-if="$slots.default" class="zgy-gnode__body">
        <slot />
      </div>
    </div>
  </article>
</template>

<style scoped>
/* Visual primitive only — zero workflow/execution logic. 2D translate keeps vector text crisp at any canvas zoom. */
.zgy-gnode {
  --zgy-node-accent: var(--zgy-accent);
  position: absolute;
  top: 0;
  left: 0;
  display: flex;
  flex-direction: column;
  border-radius: var(--zgy-r-panel);
  background: var(--zgy-glass-surface-strong);
  border: 1px solid var(--zgy-soft-border);
  box-shadow: var(--zgy-shadow-surface);
  color: var(--zgy-text);
  outline: none;
  user-select: none;
  contain: layout style;
  transition:
    border-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    opacity var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-gnode:hover:not(.zgy-gnode--disabled) {
  border-color: var(--zgy-highlight);
}

.zgy-gnode--selected,
.zgy-gnode--selected:hover {
  border-color: var(--zgy-node-accent);
  box-shadow:
    0 0 0 1px var(--zgy-node-accent),
    var(--zgy-shadow-overlay);
}

.zgy-gnode--active {
  border-color: var(--zgy-accent-hover);
}

.zgy-gnode--dragging {
  cursor: grabbing;
  z-index: 20;
  box-shadow: 0 18px 42px rgba(0, 0, 0, 0.52), 0 0 0 1px var(--zgy-node-accent);
}

.zgy-gnode--disabled {
  opacity: 0.55;
}

.zgy-gnode--bypassed {
  opacity: 0.68;
  border-style: dashed;
}

.zgy-gnode__accent {
  height: 2.5px;
  margin: 0 14px;
  border-radius: 0 0 999px 999px;
  background: var(--zgy-node-accent);
  opacity: 0.90;
}

.zgy-gnode__header {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  padding: 8px 10px;
  background: color-mix(in srgb, var(--zgy-node-accent) 9%, transparent);
  border-bottom: 1px solid var(--zgy-hairline);
  cursor: grab;
}

.zgy-gnode--locked .zgy-gnode__header {
  cursor: default;
}

.zgy-gnode--dragging .zgy-gnode__header {
  cursor: grabbing;
}

.zgy-gnode__icon {
  color: var(--zgy-node-accent);
  flex-shrink: 0;
}

.zgy-gnode__titles {
  flex: 1 1 auto;
  min-width: 0;
}

.zgy-gnode__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-gnode__subtitle {
  font-size: 10px;
  color: var(--zgy-subtle);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-gnode__status {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
  background: var(--zgy-muted);
}

.zgy-gnode__status--running {
  background: var(--zgy-accent-hover);
  animation: zgy-node-pulse 1.2s ease-in-out infinite;
}

[data-zgy-motion="reduced"] .zgy-gnode__status--running,
[data-zgy-quality="minimal"] .zgy-gnode__status--running {
  animation: none;
}

.zgy-gnode__status--success {
  background: var(--zgy-good);
}

.zgy-gnode__status--warning {
  background: var(--zgy-warn);
}

.zgy-gnode__status--error {
  background: var(--zgy-danger);
}

@keyframes zgy-node-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.zgy-gnode__collapse {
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
}

.zgy-gnode__collapse:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-gnode__content {
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-sm);
  padding: 8px 0;
}

.zgy-gnode__ports {
  display: flex;
  justify-content: space-between;
  gap: var(--zgy-sp-md);
}

.zgy-gnode__port-col {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.zgy-gnode__port-col--out {
  margin-left: auto;
  align-items: flex-end;
}

.zgy-gnode__body {
  padding: 0 10px 2px;
}
</style>
