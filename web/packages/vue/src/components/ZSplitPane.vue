<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";

export interface ZSplitPaneProps {
  modelValue?: number;
  orientation?: "horizontal" | "vertical";
  min?: number;
  max?: number;
  stackBelow?: number;
  defaultRatio?: number;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSplitPaneProps>(), {
  modelValue: 0.42,
  orientation: "horizontal",
  min: 0.15,
  max: 0.85,
  stackBelow: 480,
  defaultRatio: 0.42,
  ariaLabel: "Resize panel",
});

const emit = defineEmits<{
  "update:modelValue": [ratio: number];
}>();

const clamp = (val: number) => Math.max(props.min, Math.min(props.max, val));

const rootRef = ref<HTMLElement | null>(null);
const ratio = ref(clamp(props.modelValue));
const dragging = ref(false);
const stacked = ref(false);

watch(
  () => [props.modelValue, props.min, props.max],
  () => {
    ratio.value = clamp(props.modelValue);
  },
);

const effectiveOrientation = computed(() =>
  props.orientation === "horizontal" && stacked.value ? "vertical" : props.orientation,
);

let ro: ResizeObserver | null = null;
let roRaf = 0;

const updateStack = (width: number) => {
  if (props.orientation === "horizontal" && props.stackBelow > 0) {
    stacked.value = width > 0 && width < props.stackBelow;
  } else {
    stacked.value = false;
  }
};

watch(
  () => [props.orientation, props.stackBelow],
  () => {
    updateStack(rootRef.value?.clientWidth ?? 0);
  },
);

onMounted(() => {
  if (typeof ResizeObserver !== "undefined" && rootRef.value) {
    updateStack(rootRef.value.clientWidth);
    ro = new ResizeObserver((entries) => {
      let nextW = 0;
      for (const entry of entries) nextW = entry.contentRect.width;
      if (roRaf) return;
      roRaf = requestAnimationFrame(() => {
        roRaf = 0;
        updateStack(nextW || (rootRef.value?.clientWidth ?? 0));
      });
    });
    ro.observe(rootRef.value);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  if (roRaf) {
    cancelAnimationFrame(roRaf);
    roRaf = 0;
  }
});

const updateFromPointer = (e: PointerEvent) => {
  const el = rootRef.value;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  const next =
    effectiveOrientation.value === "horizontal"
      ? rect.width > 0
        ? (e.clientX - rect.left) / rect.width
        : ratio.value
      : rect.height > 0
        ? (e.clientY - rect.top) / rect.height
        : ratio.value;
  const clamped = Number(clamp(next).toFixed(4));
  ratio.value = clamped;
  emit("update:modelValue", clamped);
};

const onPointerDown = (e: PointerEvent) => {
  if (e.button !== 0) return;
  e.preventDefault();
  dragging.value = true;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onPointerMove = (e: PointerEvent) => {
  if (!dragging.value) return;
  updateFromPointer(e);
};

const onPointerUp = (e: PointerEvent) => {
  if (!dragging.value) return;
  dragging.value = false;
  (e.currentTarget as HTMLElement)?.releasePointerCapture?.(e.pointerId);
};

const onDoubleClick = () => {
  const clamped = clamp(props.defaultRatio);
  ratio.value = clamped;
  emit("update:modelValue", clamped);
};

const onKeyDown = (e: KeyboardEvent) => {
  const step = e.shiftKey ? 0.1 : 0.03;
  const decKey = effectiveOrientation.value === "horizontal" ? "ArrowLeft" : "ArrowUp";
  const incKey = effectiveOrientation.value === "horizontal" ? "ArrowRight" : "ArrowDown";
  if (e.key === decKey) {
    e.preventDefault();
    const next = Number(clamp(ratio.value - step).toFixed(4));
    ratio.value = next;
    emit("update:modelValue", next);
  } else if (e.key === incKey) {
    e.preventDefault();
    const next = Number(clamp(ratio.value + step).toFixed(4));
    ratio.value = next;
    emit("update:modelValue", next);
  } else if (e.key === "Home") {
    e.preventDefault();
    ratio.value = props.min;
    emit("update:modelValue", props.min);
  } else if (e.key === "End") {
    e.preventDefault();
    ratio.value = props.max;
    emit("update:modelValue", props.max);
  }
};

const firstStyle = computed(() =>
  stacked.value
    ? { flex: "0 0 auto" }
    : { flexBasis: `${(ratio.value * 100).toFixed(2)}%`, flexGrow: 0, flexShrink: 0 },
);
</script>

<template>
  <div
    ref="rootRef"
    class="zgy-split"
    :class="[
      `zgy-split--${effectiveOrientation}`,
      { 'zgy-split--dragging': dragging, 'zgy-split--stacked': stacked },
    ]"
  >
    <div class="zgy-split__pane" :style="firstStyle">
      <slot name="first" />
    </div>
    <div
      class="zgy-split__handle"
      role="separator"
      tabindex="0"
      :aria-label="ariaLabel"
      :aria-orientation="effectiveOrientation === 'horizontal' ? 'vertical' : 'horizontal'"
      :aria-valuenow="Math.round(ratio * 100)"
      :aria-valuemin="Math.round(min * 100)"
      :aria-valuemax="Math.round(max * 100)"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerUp"
      @dblclick="onDoubleClick"
      @keydown="onKeyDown"
    >
      <span class="zgy-split__grip" aria-hidden="true" />
    </div>
    <div class="zgy-split__pane zgy-split__pane--second">
      <slot name="second" />
    </div>
  </div>
</template>

<style scoped>
.zgy-split {
  display: flex;
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
}

.zgy-split--horizontal {
  flex-direction: row;
}

.zgy-split--vertical {
  flex-direction: column;
}

.zgy-split--stacked {
  gap: var(--zgy-sp-md);
}

.zgy-split__pane {
  min-width: 0;
  min-height: 0;
  overflow: auto;
}

.zgy-split__pane--second {
  flex: 1 1 auto;
}

.zgy-split__handle {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: var(--zgy-r-hair);
  transition: background-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-split--horizontal > .zgy-split__handle {
  width: var(--zgy-ctrl-splitter-handle);
  cursor: col-resize;
}

.zgy-split--vertical > .zgy-split__handle {
  height: var(--zgy-ctrl-splitter-handle);
  cursor: row-resize;
}

.zgy-split--stacked > .zgy-split__handle {
  display: none;
}

.zgy-split__handle:hover,
.zgy-split--dragging > .zgy-split__handle {
  background: var(--zgy-control-hover);
}

.zgy-split__grip {
  border-radius: var(--zgy-r-pill);
  background: var(--zgy-border);
  transition:
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    height var(--zgy-dur-hover) var(--zgy-ease-standard),
    width var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-split--horizontal > .zgy-split__handle > .zgy-split__grip {
  width: 2px;
  height: 28px;
}

.zgy-split--vertical > .zgy-split__handle > .zgy-split__grip {
  width: 28px;
  height: 2px;
}

.zgy-split__handle:hover > .zgy-split__grip,
.zgy-split--dragging > .zgy-split__handle > .zgy-split__grip {
  background: var(--zgy-accent);
}

.zgy-split--horizontal > .zgy-split__handle:hover > .zgy-split__grip,
.zgy-split--horizontal.zgy-split--dragging > .zgy-split__handle > .zgy-split__grip {
  height: 44px;
}

.zgy-split--vertical > .zgy-split__handle:hover > .zgy-split__grip,
.zgy-split--vertical.zgy-split--dragging > .zgy-split__handle > .zgy-split__grip {
  width: 44px;
}
</style>
