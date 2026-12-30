<script setup lang="ts">
import { computed, ref } from "vue";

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

const span = computed(() => Math.max(0.0001, props.max - props.min));

const snap = (raw: number) => {
  const step = props.step > 0 ? props.step : 1;
  const clamped = Math.max(props.min, Math.min(props.max, raw));
  const snapped = props.min + Math.round((clamped - props.min) / step) * step;
  const decimals = (String(step).split(".")[1] ?? "").length;
  return Number(Math.max(props.min, Math.min(props.max, snapped)).toFixed(decimals));
};

const normalized = computed<[number, number]>(() => {
  const a = snap(props.modelValue[0]);
  const b = snap(props.modelValue[1]);
  const lo = Math.min(a, b);
  const hi = Math.max(a, b);
  return [lo, Math.max(lo, hi)];
});

const loPct = computed(() => ((normalized.value[0] - props.min) / span.value) * 100);
const hiPct = computed(() => ((normalized.value[1] - props.min) / span.value) * 100);

const display = (v: number) => (props.formatValue ? props.formatValue(v) : String(v));

const updateThumb = (thumb: 0 | 1, rawValue: number, emitChange: boolean) => {
  const gap = Math.max(0, props.minGap);
  let [lo, hi] = normalized.value;
  if (thumb === 0) {
    lo = Math.min(snap(rawValue), hi - gap);
    lo = Math.max(props.min, lo);
  } else {
    hi = Math.max(snap(rawValue), lo + gap);
    hi = Math.min(props.max, hi);
  }
  const next: [number, number] = [lo, hi];
  emit("update:modelValue", next);
  if (emitChange) emit("change", next);
};

const valueFromPointer = (e: PointerEvent) => {
  const el = trackRef.value;
  if (!el) return props.min;
  const r = el.getBoundingClientRect();
  const ratio = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width)));
  return props.min + ratio * span.value;
};

const onTrackDown = (e: PointerEvent) => {
  if (props.disabled) return;
  const val = valueFromPointer(e);
  const [lo, hi] = normalized.value;
  activeThumb = Math.abs(val - lo) <= Math.abs(val - hi) ? 0 : 1;
  activePid = e.pointerId;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
  updateThumb(activeThumb, val, false);
};

const onThumbDown = (thumb: 0 | 1, e: PointerEvent) => {
  if (props.disabled) return;
  e.stopPropagation();
  activeThumb = thumb;
  activePid = e.pointerId;
  trackRef.value?.setPointerCapture?.(e.pointerId);
};

const onPointerMove = (e: PointerEvent) => {
  if (activeThumb === null || activePid !== e.pointerId) return;
  updateThumb(activeThumb, valueFromPointer(e), false);
};

const onPointerUp = (e: PointerEvent) => {
  if (activeThumb === null || activePid !== e.pointerId) return;
  emit("change", normalized.value);
  activeThumb = null;
  activePid = null;
};

const onThumbKeyDown = (thumb: 0 | 1, e: KeyboardEvent) => {
  if (props.disabled) return;
  const step = props.step * (e.shiftKey ? 10 : 1);
  const current = normalized.value[thumb];
  let next: number | null = null;
  if (e.key === "ArrowRight" || e.key === "ArrowUp") next = current + step;
  else if (e.key === "ArrowLeft" || e.key === "ArrowDown") next = current - step;
  else if (e.key === "Home") next = thumb === 0 ? props.min : normalized.value[0] + props.minGap;
  else if (e.key === "End") next = thumb === 1 ? props.max : normalized.value[1] - props.minGap;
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
      @pointercancel="onPointerUp"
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
        :style="{ left: `${loPct}%` }"
        :disabled="disabled"
        :aria-label="`${ariaLabel} minimum`"
        :aria-valuemin="min"
        :aria-valuemax="normalized[1] - minGap"
        :aria-valuenow="normalized[0]"
        @pointerdown="onThumbDown(0, $event)"
        @keydown="onThumbKeyDown(0, $event)"
      />
      <button
        type="button"
        role="slider"
        class="zgy-range__thumb"
        :style="{ left: `${hiPct}%` }"
        :disabled="disabled"
        :aria-label="`${ariaLabel} maximum`"
        :aria-valuemin="normalized[0] + minGap"
        :aria-valuemax="max"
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
