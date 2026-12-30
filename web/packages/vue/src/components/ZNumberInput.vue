<script setup lang="ts">
import { computed, ref, watch } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZNumberInputProps {
  modelValue: number;
  min?: number;
  max?: number;
  step?: number;
  precision?: number;
  label?: string;
  unit?: string;
  scrub?: boolean;
  wheel?: boolean;
  disabled?: boolean;
  readonly?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZNumberInputProps>(), {
  min: -Infinity,
  max: Infinity,
  step: 1,
  precision: 0,
  label: undefined,
  unit: undefined,
  scrub: true,
  wheel: true,
  disabled: false,
  readonly: false,
  ariaLabel: undefined,
});

const emit = defineEmits<{
  "update:modelValue": [value: number];
  change: [value: number];
}>();

const draft = ref("");
const focused = ref(false);
const scrubbing = ref(false);
let scrubStartX = 0;
let scrubStartVal = 0;
let scrubLastVal = 0;
let scrubChanged = false;
let canceling = false;
let lastCommittedVal: number | null = null;

const clamp = (val: number) => {
  const clamped = Math.min(props.max, Math.max(props.min, val));
  const factor = 10 ** props.precision;
  return Math.round(clamped * factor) / factor;
};

const formatted = computed(() => props.modelValue.toFixed(props.precision));

watch(
  () => [props.modelValue, props.precision],
  () => {
    if (!focused.value) draft.value = formatted.value;
  },
  { immediate: true },
);

const commit = (raw: number, emitChange = true) => {
  if (!Number.isFinite(raw)) {
    draft.value = formatted.value;
    return;
  }
  const next = clamp(raw);
  draft.value = next.toFixed(props.precision);
  emit("update:modelValue", next);
  if (emitChange && next !== lastCommittedVal) {
    lastCommittedVal = next;
    emit("change", next);
  }
};

const bump = (direction: 1 | -1, multiplier = 1) => {
  if (props.disabled || props.readonly) return;
  let base = props.modelValue;
  if (focused.value) {
    const parsed = Number.parseFloat(draft.value);
    if (Number.isFinite(parsed)) base = parsed;
  }
  commit(base + direction * props.step * multiplier);
};

const onFocus = () => {
  focused.value = true;
  canceling = false;
  lastCommittedVal = props.modelValue;
  draft.value = formatted.value;
};

const onBlur = () => {
  focused.value = false;
  if (canceling) {
    canceling = false;
    draft.value = formatted.value;
    return;
  }
  const parsed = Number.parseFloat(draft.value);
  commit(parsed);
};

const onInput = (e: Event) => {
  draft.value = (e.target as HTMLInputElement).value;
};

const onKeyDown = (e: KeyboardEvent) => {
  const mult = e.shiftKey ? 10 : e.altKey ? 0.1 : 1;
  if (e.key === "ArrowUp") {
    e.preventDefault();
    bump(1, mult);
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    bump(-1, mult);
  } else if (e.key === "Enter") {
    const parsed = Number.parseFloat(draft.value);
    commit(parsed);
  } else if (e.key === "Escape") {
    canceling = true;
    draft.value = formatted.value;
    (e.target as HTMLInputElement).blur();
  }
};

const onWheel = (e: WheelEvent) => {
  if (!props.wheel || !focused.value || props.disabled || props.readonly) return;
  e.preventDefault();
  const mult = e.shiftKey ? 10 : e.altKey ? 0.1 : 1;
  bump(e.deltaY < 0 ? 1 : -1, mult);
};

const onScrubDown = (e: PointerEvent) => {
  if (!props.scrub || props.disabled || props.readonly || e.button !== 0) return;
  e.preventDefault();
  scrubbing.value = true;
  scrubStartX = e.clientX;
  scrubStartVal = props.modelValue;
  scrubLastVal = props.modelValue;
  scrubChanged = false;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
};

const onScrubMove = (e: PointerEvent) => {
  if (!scrubbing.value) return;
  const mult = e.shiftKey ? 10 : e.altKey ? 0.1 : 1;
  const dx = e.clientX - scrubStartX;
  const deltaSteps = Math.round(dx / 3);
  const next = clamp(scrubStartVal + deltaSteps * props.step * mult);
  if (next !== scrubLastVal) {
    scrubLastVal = next;
    scrubChanged = true;
    commit(next, false);
  }
};

const onScrubUp = (e: PointerEvent) => {
  if (!scrubbing.value) return;
  scrubbing.value = false;
  (e.currentTarget as HTMLElement)?.releasePointerCapture?.(e.pointerId);
  if (scrubChanged) {
    lastCommittedVal = scrubLastVal;
    emit("change", scrubLastVal);
  }
};
</script>

<template>
  <div
    class="zgy-num"
    :class="{
      'zgy-num--disabled': disabled,
      'zgy-num--readonly': readonly,
      'zgy-num--scrubbing': scrubbing,
    }"
  >
    <span
      v-if="label"
      class="zgy-num__label"
      :class="{ 'zgy-num__label--scrub': scrub && !disabled && !readonly }"
      @pointerdown="onScrubDown"
      @pointermove="onScrubMove"
      @pointerup="onScrubUp"
      @pointercancel="onScrubUp"
    >
      {{ label }}
    </span>
    <span
      v-else-if="scrub"
      class="zgy-num__grip"
      aria-hidden="true"
      title="Drag horizontally to adjust"
      @pointerdown="onScrubDown"
      @pointermove="onScrubMove"
      @pointerup="onScrubUp"
      @pointercancel="onScrubUp"
    />
    <input
      class="zgy-num__input"
      type="text"
      inputmode="decimal"
      :value="focused ? draft : formatted"
      :disabled="disabled"
      :readonly="readonly"
      :aria-label="ariaLabel || label"
      role="spinbutton"
      :aria-valuenow="modelValue"
      :aria-valuemin="Number.isFinite(min) ? min : undefined"
      :aria-valuemax="Number.isFinite(max) ? max : undefined"
      @focus="onFocus"
      @blur="onBlur"
      @input="onInput"
      @keydown="onKeyDown"
      @wheel="onWheel"
    />
    <span v-if="unit" class="zgy-num__unit">{{ unit }}</span>
    <div class="zgy-num__steppers">
      <button
        type="button"
        class="zgy-num__step"
        tabindex="-1"
        aria-label="Increment"
        :disabled="disabled || readonly || modelValue >= max"
        @click="bump(1)"
      >
        <ZIcon name="chevron-up" :size="10" />
      </button>
      <button
        type="button"
        class="zgy-num__step"
        tabindex="-1"
        aria-label="Decrement"
        :disabled="disabled || readonly || modelValue <= min"
        @click="bump(-1)"
      >
        <ZIcon name="chevron-down" :size="10" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.zgy-num {
  display: inline-flex;
  align-items: stretch;
  width: 100%;
  min-height: var(--zgy-h-sm);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  overflow: hidden;
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-num:hover:not(.zgy-num--disabled):not(.zgy-num--readonly) {
  border-color: var(--zgy-highlight);
}

.zgy-num:focus-within:not(.zgy-num--disabled),
.zgy-num--scrubbing {
  border-color: var(--zgy-accent);
}

.zgy-num--disabled {
  background: var(--zgy-surface);
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-num__label {
  display: inline-flex;
  align-items: center;
  padding: 0 8px;
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  background: var(--zgy-surface);
  border-right: 1px solid var(--zgy-hairline);
  white-space: nowrap;
  user-select: none;
}

.zgy-num__label--scrub {
  cursor: ew-resize;
}

.zgy-num__grip {
  width: 6px;
  flex-shrink: 0;
  cursor: ew-resize;
  background: transparent;
}

.zgy-num__grip:hover {
  background: var(--zgy-control-hover);
}

.zgy-num__input {
  flex: 1 1 auto;
  min-width: 0;
  padding: 0 0 0 var(--zgy-ctrl-field-pad-x);
  border: 0;
  background: transparent;
  color: inherit;
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-small);
  font-variant-numeric: tabular-nums;
  outline: none;
}

.zgy-num__unit {
  display: inline-flex;
  align-items: center;
  padding: 0 4px;
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  user-select: none;
}

.zgy-num__steppers {
  display: flex;
  flex-direction: column;
  width: 22px;
  flex-shrink: 0;
}

.zgy-num__step {
  flex: 1 1 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-num__step:hover:not(:disabled) {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-num__step:active:not(:disabled) {
  background: var(--zgy-selected);
}

.zgy-num__step:disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}
</style>
