<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import ZPopover from "./ZPopover.vue";

export interface ZColorPickerProps {
  modelValue: string;
  swatches?: string[];
  label?: string;
  disabled?: boolean;
  showHex?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZColorPickerProps>(), {
  swatches: () => [
    "#4D78A8",
    "#6D9BC9",
    "#6FA88E",
    "#C9A563",
    "#C4747C",
    "#8A7CB8",
    "#2F3742",
    "#E6EDF5",
  ],
  label: undefined,
  disabled: false,
  showHex: true,
  ariaLabel: "Color picker",
});

const emit = defineEmits<{
  "update:modelValue": [hex: string];
  change: [hex: string];
}>();

const clamp = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v));

const normalizeHex = (raw: string): string | null => {
  const cleaned = raw.trim().replace(/^#/, "");
  if (/^[0-9a-fA-F]{3}$/.test(cleaned)) {
    const expanded = cleaned
      .split("")
      .map((ch) => ch + ch)
      .join("");
    return `#${expanded.toUpperCase()}`;
  }
  if (/^[0-9a-fA-F]{6}$/.test(cleaned)) {
    return `#${cleaned.toUpperCase()}`;
  }
  return null;
};

const hexToRgb = (hex: string): [number, number, number] => {
  const norm = normalizeHex(hex) ?? "#4D78A8";
  const r = parseInt(norm.slice(1, 3), 16);
  const g = parseInt(norm.slice(3, 5), 16);
  const b = parseInt(norm.slice(5, 7), 16);
  return [r, g, b];
};

const rgbToHex = (r: number, g: number, b: number): string => {
  const toHex = (n: number) => clamp(Math.round(n), 0, 255).toString(16).padStart(2, "0");
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`.toUpperCase();
};

const rgbToHsv = (r: number, g: number, b: number): [number, number, number] => {
  const rn = r / 255;
  const gn = g / 255;
  const bn = b / 255;
  const max = Math.max(rn, gn, bn);
  const min = Math.min(rn, gn, bn);
  const d = max - min;
  let h = 0;
  if (d > 0) {
    if (max === rn) h = ((gn - bn) / d + (gn < bn ? 6 : 0)) * 60;
    else if (max === gn) h = ((bn - rn) / d + 2) * 60;
    else h = ((rn - gn) / d + 4) * 60;
  }
  const s = max === 0 ? 0 : d / max;
  return [Math.round(h), s, max];
};

const hsvToRgb = (h: number, s: number, v: number): [number, number, number] => {
  const hn = ((h % 360) + 360) % 360;
  const c = v * s;
  const x = c * (1 - Math.abs(((hn / 60) % 2) - 1));
  const m = v - c;
  let r = 0;
  let g = 0;
  let b = 0;
  if (hn < 60) [r, g, b] = [c, x, 0];
  else if (hn < 120) [r, g, b] = [x, c, 0];
  else if (hn < 180) [r, g, b] = [0, c, x];
  else if (hn < 240) [r, g, b] = [0, x, c];
  else if (hn < 300) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  return [Math.round((r + m) * 255), Math.round((g + m) * 255), Math.round((b + m) * 255)];
};

const normalizedValue = computed(() => normalizeHex(props.modelValue) ?? "#4D78A8");
const initRgb = hexToRgb(normalizedValue.value);
const initHsv = rgbToHsv(...initRgb);

const hue = ref(initHsv[0]);
const sat = ref(initHsv[1]);
const val = ref(initHsv[2]);
const hexDraft = ref(normalizedValue.value);
const svRef = ref<HTMLElement | null>(null);
let svPid: number | null = null;

watch(normalizedValue, (next) => {
  hexDraft.value = next;
  const [r, g, b] = hexToRgb(next);
  const [h, s, v] = rgbToHsv(r, g, b);
  if (s > 0.001 && !(h === 0 && hue.value === 360)) hue.value = h;
  sat.value = s;
  val.value = v;
});

watch(svRef, (el) => {
  if (!el) svPid = null;
});

watch(() => props.disabled, (isDisabled) => {
  if (isDisabled) svPid = null;
});

onBeforeUnmount(() => {
  svPid = null;
});

const rgb = computed(() => hsvToRgb(hue.value, sat.value, val.value));

const commitHex = (hex: string) => {
  const norm = normalizeHex(hex);
  if (!norm) {
    hexDraft.value = normalizedValue.value;
    return;
  }
  hexDraft.value = norm;
  emit("update:modelValue", norm);
  emit("change", norm);
};

const commitHsv = (h: number, s: number, v: number) => {
  hue.value = clamp(h, 0, 360);
  sat.value = clamp(s, 0, 1);
  val.value = clamp(v, 0, 1);
  const [r, g, b] = hsvToRgb(hue.value, sat.value, val.value);
  commitHex(rgbToHex(r, g, b));
};

const updateSvFromPointer = (e: PointerEvent) => {
  const pad = svRef.value;
  if (!pad) return;
  const rect = pad.getBoundingClientRect();
  const nx = clamp((e.clientX - rect.left) / Math.max(1, rect.width), 0, 1);
  const ny = clamp((e.clientY - rect.top) / Math.max(1, rect.height), 0, 1);
  commitHsv(hue.value, nx, 1 - ny);
};

const onSvDown = (e: PointerEvent) => {
  if (props.disabled || e.button !== 0) return;
  svPid = e.pointerId;
  (e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId);
  updateSvFromPointer(e);
};

const onSvMove = (e: PointerEvent) => {
  if (props.disabled || svPid !== e.pointerId) return;
  if (e.pointerType === "mouse" && e.buttons === 0) {
    svPid = null;
    return;
  }
  updateSvFromPointer(e);
};

const onSvUp = (e: PointerEvent) => {
  if (svPid !== e.pointerId) return;
  const el = e.currentTarget as HTMLElement | null;
  if (el?.hasPointerCapture?.(e.pointerId)) {
    el.releasePointerCapture(e.pointerId);
  }
  svPid = null;
};

const onSvLostCapture = () => {
  svPid = null;
};

const onSvKeyDown = (e: KeyboardEvent) => {
  const step = e.shiftKey ? 0.1 : 0.02;
  if (e.key === "ArrowRight") {
    e.preventDefault();
    commitHsv(hue.value, sat.value + step, val.value);
  } else if (e.key === "ArrowLeft") {
    e.preventDefault();
    commitHsv(hue.value, sat.value - step, val.value);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    commitHsv(hue.value, sat.value, val.value + step);
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    commitHsv(hue.value, sat.value, val.value - step);
  }
};

const onHueInput = (e: Event) => {
  const nextHue = Number((e.target as HTMLInputElement).value);
  if (!Number.isNaN(nextHue)) commitHsv(nextHue, sat.value, val.value);
};

const onRgbInput = (channel: 0 | 1 | 2, e: Event) => {
  const num = Number((e.target as HTMLInputElement).value);
  if (Number.isNaN(num)) return;
  const next: [number, number, number] = [...rgb.value];
  next[channel] = clamp(Math.round(num), 0, 255);
  const [h, s, v] = rgbToHsv(...next);
  if (s > 0.001) hue.value = h;
  sat.value = s;
  val.value = v;
  commitHex(rgbToHex(...next));
};

const onSwatchPick = (hex: string) => {
  const norm = normalizeHex(hex);
  if (!norm) return;
  const [r, g, b] = hexToRgb(norm);
  const [h, s, v] = rgbToHsv(r, g, b);
  if (s > 0.001) hue.value = h;
  sat.value = s;
  val.value = v;
  commitHex(norm);
};

const svStyle = computed(() => ({
  backgroundColor: `hsl(${hue.value}, 100%, 50%)`,
}));

const thumbStyle = computed(() => ({
  left: `${sat.value * 100}%`,
  top: `${(1 - val.value) * 100}%`,
  backgroundColor: normalizedValue.value,
}));
</script>

<template>
  <ZPopover placement="bottom" :width="256" :disabled="disabled">
    <button
      type="button"
      class="zgy-color-trigger"
      :class="{ 'zgy-color-trigger--disabled': disabled }"
      :disabled="disabled"
      :aria-label="label || ariaLabel"
    >
      <span class="zgy-color-trigger__swatch" :style="{ backgroundColor: normalizedValue }" />
      <span v-if="label" class="zgy-color-trigger__label">{{ label }}</span>
      <span v-if="showHex" class="zgy-color-trigger__hex">{{ normalizedValue }}</span>
    </button>

    <template #content>
      <div class="zgy-color">
        <div
          ref="svRef"
          class="zgy-color__sv"
          :style="svStyle"
          tabindex="0"
          role="slider"
          aria-label="Saturation and brightness"
          :aria-valuetext="`S ${Math.round(sat * 100)}%, V ${Math.round(val * 100)}%`"
          @pointerdown="onSvDown"
          @pointermove="onSvMove"
          @pointerup="onSvUp"
          @pointercancel="onSvUp"
          @lostpointercapture="onSvLostCapture"
          @keydown="onSvKeyDown"
        >
          <span class="zgy-color__sv-white" />
          <span class="zgy-color__sv-black" />
          <span class="zgy-color__thumb" :style="thumbStyle" />
        </div>

        <input
          type="range"
          min="0"
          max="360"
          step="1"
          class="zgy-color__hue"
          aria-label="Hue"
          :value="hue"
          @input="onHueInput"
        />

        <div class="zgy-color__fields">
          <label class="zgy-color__field zgy-color__field--hex">
            <span>HEX</span>
            <input
              v-model="hexDraft"
              type="text"
              class="zgy-color__input"
              aria-label="Hex color"
              @keydown.enter="commitHex(hexDraft)"
              @blur="commitHex(hexDraft)"
            />
          </label>
          <label class="zgy-color__field">
            <span>R</span>
            <input
              type="number"
              min="0"
              max="255"
              class="zgy-color__input"
              aria-label="Red"
              :value="rgb[0]"
              @input="onRgbInput(0, $event)"
            />
          </label>
          <label class="zgy-color__field">
            <span>G</span>
            <input
              type="number"
              min="0"
              max="255"
              class="zgy-color__input"
              aria-label="Green"
              :value="rgb[1]"
              @input="onRgbInput(1, $event)"
            />
          </label>
          <label class="zgy-color__field">
            <span>B</span>
            <input
              type="number"
              min="0"
              max="255"
              class="zgy-color__input"
              aria-label="Blue"
              :value="rgb[2]"
              @input="onRgbInput(2, $event)"
            />
          </label>
        </div>

        <div v-if="swatches.length > 0" class="zgy-color__swatches" role="listbox" aria-label="Color presets">
          <button
            v-for="swatch in swatches"
            :key="swatch"
            type="button"
            role="option"
            class="zgy-color__swatch"
            :class="{ 'zgy-color__swatch--active': normalizeHex(swatch) === normalizedValue }"
            :style="{ backgroundColor: swatch }"
            :aria-label="`Select color ${swatch}`"
            :aria-selected="normalizeHex(swatch) === normalizedValue ? 'true' : 'false'"
            @click="onSwatchPick(swatch)"
          />
        </div>
      </div>
    </template>
  </ZPopover>
</template>

<style scoped>
.zgy-color-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 10px 0 6px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  cursor: pointer;
}

.zgy-color-trigger:hover:not(:disabled) {
  border-color: var(--zgy-accent);
}

.zgy-color-trigger--disabled,
.zgy-color-trigger:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.zgy-color-trigger__swatch {
  width: 18px;
  height: 18px;
  border-radius: 5px;
  border: 1px solid rgba(255, 255, 255, 0.25);
  box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.16);
  flex-shrink: 0;
}

.zgy-color-trigger__label {
  color: var(--zgy-text);
  font-weight: 500;
}

.zgy-color-trigger__hex {
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}

.zgy-color {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.zgy-color__sv {
  position: relative;
  height: 132px;
  border-radius: 8px;
  overflow: hidden;
  cursor: crosshair;
  touch-action: none;
  outline: none;
}

.zgy-color__sv:focus-visible {
  box-shadow: 0 0 0 2px var(--zgy-accent);
}

.zgy-color__sv-white,
.zgy-color__sv-black {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.zgy-color__sv-white {
  background: linear-gradient(90deg, #ffffff 0%, transparent 100%);
}

.zgy-color__sv-black {
  background: linear-gradient(0deg, #000000 0%, transparent 100%);
}

.zgy-color__thumb {
  position: absolute;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.45);
  transform: translate(-50%, -50%);
  pointer-events: none;
}

.zgy-color__hue {
  width: 100%;
  height: 10px;
  margin: 0;
  appearance: none;
  border-radius: 999px;
  background: linear-gradient(
    90deg,
    #ff0000 0%,
    #ffff00 17%,
    #00ff00 33%,
    #00ffff 50%,
    #0000ff 67%,
    #ff00ff 83%,
    #ff0000 100%
  );
  cursor: pointer;
}

.zgy-color__hue::-webkit-slider-thumb {
  appearance: none;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #ffffff;
  border: 1px solid rgba(0, 0, 0, 0.28);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
}

.zgy-color__fields {
  display: grid;
  grid-template-columns: 1.8fr 1fr 1fr 1fr;
  gap: 6px;
}

.zgy-color__field {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 9px;
  font-family: var(--zgy-font-mono);
  color: var(--zgy-subtle);
}

.zgy-color__input {
  width: 100%;
  box-sizing: border-box;
  height: 26px;
  padding: 0 5px;
  border-radius: 6px;
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  font-family: var(--zgy-font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.zgy-color__swatches {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  gap: 5px;
}

.zgy-color__swatch {
  width: 100%;
  aspect-ratio: 1;
  padding: 0;
  border-radius: 5px;
  border: 1px solid rgba(255, 255, 255, 0.24);
  cursor: pointer;
}

.zgy-color__swatch--active {
  outline: 2px solid var(--zgy-accent);
  outline-offset: 1px;
}
</style>
