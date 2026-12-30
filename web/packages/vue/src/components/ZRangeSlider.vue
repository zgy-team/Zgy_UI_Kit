<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";

export interface ZRangeSliderProps {
  modelValue: [number, number];
  min?: number;
  max?: number;
  step?: number;
  minGap?: number;
  disabled?: boolean;
  showValues?: boolean;
  formatValue?: (value: number) => string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZRangeSliderProps>(), {
  min: 0,
  max: 100,
  step: 1,
  minGap: 0,
  disabled: false,
  showValues: true,
  formatValue: undefined,
  ariaLabel: "Range slider",
});

const emit = defineEmits<{
  "update:modelValue": [value: [number, number]];
  change: [value: [number, number]];
}>();

const trackRef = ref<HTMLElement | null>(null);
let activeThumb: 0 | 1 | null = null;
let activePid: number | null = null;

const safeStep = computed(() => (Number.isFinite(props.step) && props.step > 0 ? props.step : 1));
const safeMin = computed(() => (Number.isFinite(props.min) ? props.min : 0));
const safeMax = computed(() => (Number.isFinite(props.max) && props.max >= safeMin.value ? props.max : safeMin.value));
const span = computed(() => Math.max(0.0001, safeMax.value - safeMin.value));

const snap = (raw: number, mode: "round" | "floor" | "ceil" = "round") => {
  const step = safeStep.value;
  const fallback = Number.isFinite(raw) ? raw : safeMin.value;
  const clamped = Math.max(safeMin.value, Math.min(safeMax.value, fallback));
  const rawSteps = (clamped - safeMin.value) / step;
  const steps = mode === "floor" ? Math.floor(rawSteps + 1e-9) : mode === "ceil" ? Math.ceil(rawSteps - 1e-9) : Math.round(rawSteps);
  const snapped = safeMin.value + steps * step;
  const decimals = (String(step).split(".")[1] ?? "").length;
  return Number(Math.max(safeMin.value, Math.min(safeMax.value, snapped)).toFixed(decimals));
};

const normalized = computed<[number, number]>(() => {
  const a = snap(props.modelValue[0]);
  const b = snap(props.modelValue[1]);
  const lo = Math.min(a, b);
  const hi = Math.max(a, b);
  return [lo, Math.max(lo, hi)];
});

const loPct = computed(() => ((normalized.value[0] - safeMin.value) / span.value) * 100);
const hiPct = computed(() => ((normalized.value[1] - safeMin.value) / span.value) * 100);

const display = (v: number) => (props.formatValue ? props.formatValue(v) : String(v));

const updateThumb = (thumb: 0 | 1, rawValue: number, emitChange: boolean) => {
  if (props.disabled) return;
  const gap = Math.max(0, Number.isFinite(props.minGap) ? props.minGap : 0);
  let [lo, hi] = normalized.value;
  if (thumb === 0) {
    const maxLo = snap(hi - gap, "floor");
    lo = Math.max(safeMin.value, Math.min(snap(rawValue), maxLo));
  } else {
    const minHi = snap(lo + gap, "ceil");
    hi = Math.min(safeMax.value, Math.max(snap(rawValue), minHi));
  }
  const next: [number, number] = [lo, hi];
  emit("update:modelValue", next);
  if (emitChange) emit("change", next);
};

const valueFromPointer = (e: PointerEvent) => {
  const el = trackRef.value;
  if (!el) return safeMin.value;
  const r = el.getBoundingClientRect();
  const ratio = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width)));
  return safeMin.value + ratio * span.value;
};

const releaseCapture = (pid: number | null) => {
  const el = trackRef.value;
  if (pid !== null && el?.hasPointerCapture?.(pid)) {
    el.releasePointerCapture(pid);
  }
};

const cancelDrag = () => {
  releaseCapture(activePid);
  activeThumb = null;
  activePid = null;
};

watch(() => props.disabled, (isDisabled) => {
  if (isDisabled) cancelDrag();
});

onBeforeUnmount(() => {
  cancelDrag();
});

const onTrackDown = (e: PointerEvent) => {
  if (props.disabled || e.button !== 0) return;
  const val = valueFromPointer(e);
  const [lo, hi] = normalized.value;
  activeThumb = lo === hi && hi >= safeMax.value ? 0 : Math.abs(val - lo) <= Math.abs(val - hi) ? 0 : 1;
  activePid = e.pointerId;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
  updateThumb(activeThumb, val, false);
};

const onThumbDown = (thumb: 0 | 1, e: PointerEvent) => {
  if (props.disabled || e.button !== 0) return;
  e.stopPropagation();
  activeThumb = thumb;
  activePid = e.pointerId;
  trackRef.value?.setPointerCapture?.(e.pointerId);
};

const onPointerMove = (e: PointerEvent) => {
  if (props.disabled || activeThumb === null || activePid !== e.pointerId) return;
  updateThumb(activeThumb, valueFromPointer(e), false);
};

const onPointerUp = (e: PointerEvent) => {
  if (activeThumb === null || activePid !== e.pointerId) return;
  releaseCapture(activePid);
  if (!props.disabled) emit("change", normalized.value);
  activeThumb = null;
  activePid = null;
};

const onThumbKeyDown = (thumb: 0 | 1, e: KeyboardEvent) => {
  if (props.disabled) return;
  const step = safeStep.value * (e.shiftKey ? 10 : 1);
  const current = normalized.value[thumb];
  let next: number | null = null;
  if (e.key === "ArrowRight" || e.key === "ArrowUp") next = current + step;
  else if (e.key === "ArrowLeft" || e.key === "ArrowDown") next = current - step;
  else if (e.key === "Home") next = thumb === 0 ? safeMin.value : normalized.value[0] + props.minGap;
  else if (e.key === "End") next = thumb === 1 ? safeMax.value : normalized.value[1] - props.minGap;
  if (next === null) return;
  e.preventDefault();
  updateThumb(thumb, next, true);
};
</script>

<template>
  <div class="zgy-range" :class="{ 'zgy-range--disabled': disabled }">
    <div v-if="showValues" class="zgy-range__readout">
      <span>{{ display(normalized[0]) }}</span>
      <span class="zgy-range__sep">–</span>
      <span>{{ display(normalized[1]) }}</span>
    </div>
    <div
      ref="trackRef"
      class="zgy-range__track"
      @pointerdown="onTrackDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="cancelDrag"
      @lostpointercapture="cancelDrag"
    >
      <div class="zgy-range__rail" />
      <div
        class="zgy-range__fill"
        :style="{ left: `${loPct}%`, width: `${Math.max(0, hiPct - loPct)}%` }"
      />
      <button
        type="button"
        role="slider"
        class="zgy-range__thumb"
        :style="{ left: `${loPct}%`, zIndex: normalized[0] === normalized[1] && normalized[1] >= safeMax ? 3 : 2 }"
        :disabled="disabled"
        :aria-label="`${ariaLabel} minimum`"
        :aria-valuemin="safeMin"
        :aria-valuemax="normalized[1] - minGap"
        :aria-valuenow="normalized[0]"
        @pointerdown="onThumbDown(0, $event)"
        @keydown="onThumbKeyDown(0, $event)"
      />
      <button
        type="button"
        role="slider"
        class="zgy-range__thumb"
        :style="{ left: `${hiPct}%`, zIndex: 2 }"
        :disabled="disabled"
        :aria-label="`${ariaLabel} maximum`"
        :aria-valuemin="normalized[0] + minGap"
        :aria-valuemax="safeMax"
        :aria-valuenow="normalized[1]"
        @pointerdown="onThumbDown(1, $event)"
        @keydown="onThumbKeyDown(1, $event)"
      />
    </div>
  </div>
</template>

<style scoped>
.zgy-range {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 100%;
}

.zgy-range--disabled {
  opacity: 0.55;
}

.zgy-range__readout {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}

.zgy-range__sep {
  color: var(--zgy-subtle);
}

.zgy-range__track {
  position: relative;
  display: flex;
  align-items: center;
  height: 22px;
  cursor: pointer;
  touch-action: none;
}

.zgy-range--disabled .zgy-range__track {
  cursor: not-allowed;
}

.zgy-range__rail {
  width: 100%;
  height: 4px;
  border-radius: 999px;
  background: var(--zgy-control-bg);
  border: 1px solid var(--zgy-hairline);
}

.zgy-range__fill {
  position: absolute;
  height: 4px;
  border-radius: 999px;
  background: var(--zgy-accent);
  pointer-events: none;
}

.zgy-range__thumb {
  position: absolute;
  width: 14px;
  height: 14px;
  padding: 0;
  border-radius: 50%;
  border: 1.5px solid var(--zgy-accent);
  background: var(--zgy-surface);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.28);
  transform: translateX(-50%);
  cursor: grab;
}

.zgy-range__thumb:active:not(:disabled) {
  cursor: grabbing;
  transform: translateX(-50%) scale(1.1);
}

.zgy-range__thumb:disabled {
  cursor: not-allowed;
}
</style>
