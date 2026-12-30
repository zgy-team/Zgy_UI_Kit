<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useSpring } from "../composables/useSpring";
import { useZgyTheme } from "../composables/useZgyTheme";

export interface ZSliderProps {
  modelValue: number;
  min?: number;
  max?: number;
  step?: number;
  defaultValue?: number;
  marks?: number[];
  orientation?: "horizontal" | "vertical";
  disabled?: boolean;
  showValue?: boolean;
  showTooltip?: boolean;
  formatValue?: (value: number) => string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSliderProps>(), {
  min: 0,
  max: 100,
  step: 1,
  defaultValue: undefined,
  marks: undefined,
  orientation: "horizontal",
  disabled: false,
  showValue: false,
  showTooltip: true,
  formatValue: undefined,
  ariaLabel: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: number];
  change: [value: number];
}>();

const themeCtx = useZgyTheme();
const trackRef = ref<HTMLElement | null>(null);
const dragging = ref(false);
const kbActive = ref(false);
let kbTimer: ReturnType<typeof setTimeout> | null = null;
let dragStartVal = 0;
let dragStartPos = 0;

const pingKbBubble = () => {
  kbActive.value = true;
  if (kbTimer) clearTimeout(kbTimer);
  kbTimer = setTimeout(() => {
    kbActive.value = false;
    kbTimer = null;
  }, 700);
};

onBeforeUnmount(() => {
  if (kbTimer) clearTimeout(kbTimer);
});

const ratio = computed(() => {
  const span = props.max - props.min;
  if (!Number.isFinite(props.modelValue) || !Number.isFinite(span) || span <= 0) return 0;
  return Math.max(0, Math.min(1, (props.modelValue - props.min) / span));
});

const visualSpring = useSpring(ratio.value, { stiffness: 460, damping: 34, precision: 0.001 });

watch(ratio, (next) => {
  if (dragging.value || themeCtx.effectiveMotionReduced.value) {
    visualSpring.jump(next);
  } else {
    visualSpring.set(next);
  }
});

const visualRatio = computed(() =>
  Math.max(0, Math.min(1, visualSpring.value.value)),
);

const bubbleTilt = computed(() =>
  Math.max(-14, Math.min(14, visualSpring.velocity.value * 12)),
);

const stepDecimals = (step: number) => {
  const s = step.toString();
  const exp = s.match(/e-(\d+)/i);
  if (exp) return Number(exp[1]);
  return (s.split(".")[1] || "").length;
};

const snap = (raw: number) => {
  const clamped = Math.min(props.max, Math.max(props.min, raw));
  if (props.step <= 0) return clamped;
  const stepped = Math.round((clamped - props.min) / props.step) * props.step + props.min;
  const decimals = stepDecimals(props.step);
  return Number(Math.min(props.max, Math.max(props.min, stepped)).toFixed(decimals));
};

const valueFromPointer = (e: PointerEvent) => {
  const el = trackRef.value;
  if (!el) return props.modelValue;
  const rect = el.getBoundingClientRect();
  let t: number;
  if (props.orientation === "vertical") {
    t = rect.height > 0 ? 1 - (e.clientY - rect.top) / rect.height : 0;
  } else {
    t = rect.width > 0 ? (e.clientX - rect.left) / rect.width : 0;
  }
  return snap(props.min + Math.max(0, Math.min(1, t)) * (props.max - props.min));
};

let lastDragVal = props.modelValue;

const onPointerDown = (e: PointerEvent) => {
  if (props.disabled || e.button !== 0) return;
  e.preventDefault();
  dragging.value = true;
  dragStartVal = valueFromPointer(e);
  lastDragVal = dragStartVal;
  dragStartPos = props.orientation === "vertical" ? e.clientY : e.clientX;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
  emit("update:modelValue", dragStartVal);
};

const onPointerMove = (e: PointerEvent) => {
  if (!dragging.value || props.disabled) return;
  let next: number;
  if (e.shiftKey && trackRef.value) {
    // Precision fine-adjust mode (0.1x sensitivity) while holding Shift.
    const rect = trackRef.value.getBoundingClientRect();
    const spanPx = props.orientation === "vertical" ? rect.height : rect.width;
    const curPos = props.orientation === "vertical" ? e.clientY : e.clientX;
    const deltaPx = props.orientation === "vertical" ? dragStartPos - curPos : curPos - dragStartPos;
    const deltaVal = spanPx > 0 ? (deltaPx / spanPx) * (props.max - props.min) * 0.1 : 0;
    next = snap(dragStartVal + deltaVal);
  } else {
    next = valueFromPointer(e);
    dragStartVal = next;
    dragStartPos = props.orientation === "vertical" ? e.clientY : e.clientX;
  }
  if (next !== lastDragVal) {
    lastDragVal = next;
    emit("update:modelValue", next);
  }
};

const onDoubleClick = () => {
  if (props.disabled || props.defaultValue === undefined) return;
  const reset = snap(props.defaultValue);
  emit("update:modelValue", reset);
  emit("change", reset);
};

const markPercent = (val: number) => {
  const span = props.max - props.min;
  if (span <= 0) return 0;
  return Math.max(0, Math.min(100, ((val - props.min) / span) * 100));
};

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled && dragging.value) {
      dragging.value = false;
    }
  },
);

const onPointerUp = (e: PointerEvent) => {
  if (!dragging.value) return;
  dragging.value = false;
  (e.currentTarget as HTMLElement)?.releasePointerCapture?.(e.pointerId);
  if (!props.disabled) emit("change", lastDragVal);
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled) return;
  let delta = 0;
  const page = Math.max(props.step * 10, (props.max - props.min) / 10);
  if (e.key === "ArrowRight" || e.key === "ArrowUp") delta = props.step;
  else if (e.key === "ArrowLeft" || e.key === "ArrowDown") delta = -props.step;
  else if (e.key === "PageUp") delta = page;
  else if (e.key === "PageDown") delta = -page;
  else if (e.key === "Home") {
    e.preventDefault();
    pingKbBubble();
    emit("update:modelValue", props.min);
    emit("change", props.min);
    return;
  } else if (e.key === "End") {
    e.preventDefault();
    pingKbBubble();
    emit("update:modelValue", props.max);
    emit("change", props.max);
    return;
  } else {
    return;
  }
  e.preventDefault();
  pingKbBubble();
  const next = snap(props.modelValue + delta);
  emit("update:modelValue", next);
  emit("change", next);
};

const displayText = computed(() =>
  props.formatValue ? props.formatValue(props.modelValue) : String(props.modelValue),
);

const fillStyle = computed(() =>
  props.orientation === "vertical"
    ? { transform: `scaleY(${visualRatio.value})` }
    : { transform: `scaleX(${visualRatio.value})` },
);

const thumbStyle = computed(() =>
  props.orientation === "vertical"
    ? { bottom: `${visualRatio.value * 100}%` }
    : { left: `${visualRatio.value * 100}%` },
);

const instant = computed(() => dragging.value || themeCtx.effectiveMotionReduced.value);
</script>

<template>
  <div
    class="zgy-slider"
    :class="[
      `zgy-slider--${orientation}`,
      {
        'zgy-slider--disabled': disabled,
        'zgy-slider--dragging': dragging,
        'zgy-slider--instant': instant,
      },
    ]"
  >
    <div
      ref="trackRef"
      class="zgy-slider__hit"
      role="slider"
      :tabindex="disabled ? -1 : 0"
      :aria-label="ariaLabel"
      :aria-orientation="orientation"
      :aria-valuemin="min"
      :aria-valuemax="max"
      :aria-valuenow="modelValue"
      :aria-disabled="disabled ? 'true' : undefined"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerUp"
      @dblclick="onDoubleClick"
      @keydown="onKeyDown"
    >
      <div class="zgy-slider__rail">
        <div class="zgy-slider__fill" :style="fillStyle" />
      </div>
      <span
        v-for="mark in marks"
        :key="mark"
        class="zgy-slider__mark"
        :style="orientation === 'vertical' ? { bottom: `${markPercent(mark)}%` } : { left: `${markPercent(mark)}%` }"
        aria-hidden="true"
      />
      <div class="zgy-slider__thumb" :style="thumbStyle">
        <span
          v-if="showTooltip && (dragging || kbActive)"
          class="zgy-slider__bubble"
          :style="orientation === 'horizontal' ? { transform: `translateX(-50%) rotate(${bubbleTilt.toFixed(1)}deg)` } : undefined"
          aria-hidden="true"
        >
          {{ displayText }}
        </span>
      </div>
    </div>
    <span v-if="showValue" class="zgy-slider__value">{{ displayText }}</span>
  </div>
</template>

<style scoped>
.zgy-slider {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  width: 100%;
  user-select: none;
  touch-action: none;
}

.zgy-slider--vertical {
  flex-direction: column;
  width: auto;
  height: 140px;
}

.zgy-slider__hit {
  position: relative;
  flex: 1 1 auto;
  display: flex;
  align-items: center;
  height: 26px;
  cursor: pointer;
  border-radius: var(--zgy-r-sm);
}

.zgy-slider--vertical .zgy-slider__hit {
  justify-content: center;
  width: 26px;
  height: 100%;
}

.zgy-slider--disabled .zgy-slider__hit {
  cursor: not-allowed;
}

.zgy-slider__rail {
  position: relative;
  width: 100%;
  height: 4px;
  border-radius: var(--zgy-r-pill);
  background: var(--zgy-input);
  border: 1px solid var(--zgy-soft-border);
  overflow: hidden;
}

.zgy-slider--vertical .zgy-slider__rail {
  width: 4px;
  height: 100%;
}

.zgy-slider__fill {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--zgy-progress-start), var(--zgy-progress-end));
  transform-origin: left center;
  transition: none;
}

.zgy-slider--vertical .zgy-slider__fill {
  background: linear-gradient(0deg, var(--zgy-progress-start), var(--zgy-progress-end));
  transform-origin: center bottom;
}

.zgy-slider--disabled .zgy-slider__fill {
  background: var(--zgy-disabled);
}

.zgy-slider__thumb {
  position: absolute;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #f3f5f8;
  border: 1px solid rgba(0, 0, 0, 0.25);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.85);
  transform: translate(-50%, 0);
  transition: transform 180ms var(--zgy-ease-spring);
}

.zgy-slider--vertical .zgy-slider__thumb {
  transform: translate(0, 50%);
}

.zgy-slider__hit:hover:not([aria-disabled="true"]) .zgy-slider__thumb {
  transform: translate(-50%, 0) scale(1.1);
}

.zgy-slider--vertical .zgy-slider__hit:hover:not([aria-disabled="true"]) .zgy-slider__thumb {
  transform: translate(0, 50%) scale(1.1);
}

.zgy-slider--dragging .zgy-slider__thumb {
  transform: translate(-50%, 0) scale(1.06);
  box-shadow: 0 0 0 3px var(--zgy-focus-ring), 0 1px 4px rgba(0, 0, 0, 0.45);
}

.zgy-slider--vertical.zgy-slider--dragging .zgy-slider__thumb {
  transform: translate(0, 50%) scale(1.06);
}

.zgy-slider--instant .zgy-slider__fill,
.zgy-slider--instant .zgy-slider__thumb {
  transition: none;
}

.zgy-slider--disabled .zgy-slider__thumb {
  background: var(--zgy-disabled);
  box-shadow: none;
}

.zgy-slider__mark {
  position: absolute;
  width: 2px;
  height: 6px;
  border-radius: 1px;
  background: var(--zgy-border);
  transform: translateX(-50%);
  pointer-events: none;
}

.zgy-slider--vertical .zgy-slider__mark {
  width: 6px;
  height: 2px;
  transform: translateY(50%);
}

.zgy-slider__bubble {
  position: absolute;
  left: 50%;
  bottom: calc(100% + 8px);
  padding: 2px 6px;
  border-radius: var(--zgy-r-sm);
  background: var(--zgy-panel);
  border: 1px solid var(--zgy-border);
  color: var(--zgy-text);
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  line-height: 1.4;
  white-space: nowrap;
  transform: translateX(-50%);
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.36);
  pointer-events: none;
}

.zgy-slider--vertical .zgy-slider__bubble {
  left: calc(100% + 8px);
  bottom: 50%;
  transform: translateY(50%);
}

.zgy-slider__value {
  min-width: 36px;
  text-align: right;
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}

[data-zgy-motion="reduced"] .zgy-slider__thumb,
[data-zgy-quality="minimal"] .zgy-slider__thumb {
  transition: none;
}
</style>
