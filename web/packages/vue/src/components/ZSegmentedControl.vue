<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useSpring } from "../composables/useSpring";
import ZIcon from "./ZIcon.vue";

export interface ZSegmentedOption {
  value: string;
  label: string;
  icon?: ZgyIconName;
  disabled?: boolean;
}

export type ZSegmentedSize = "sm" | "md";

export interface ZSegmentedControlProps {
  modelValue: string;
  options: ZSegmentedOption[];
  size?: ZSegmentedSize;
  disabled?: boolean;
  fullWidth?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSegmentedControlProps>(), {
  size: "md",
  disabled: false,
  fullWidth: false,
  ariaLabel: "Segmented control",
});

const emit = defineEmits<{
  "update:modelValue": [value: string];
  change: [value: string];
}>();

const rootRef = ref<HTMLElement | null>(null);
const itemEls = new Map<string, HTMLButtonElement>();
const setItemRef = (value: string, el: unknown) => {
  if (el instanceof HTMLButtonElement) itemEls.set(value, el);
  else itemEls.delete(value);
};
let ro: ResizeObserver | null = null;
let roRaf = 0;
const thumbReady = ref(false);

const focusableIdx = computed(() => {
  if (props.disabled) return -1;
  const matched = props.options.findIndex((o) => o.value === props.modelValue && !o.disabled);
  if (matched >= 0) return matched;
  return props.options.findIndex((o) => !o.disabled);
});

const springX = useSpring(0, { stiffness: 420, damping: 32 });
const springW = useSpring(0, { stiffness: 420, damping: 32 });

const thumbStyle = computed(() => {
  const stretch = 1 + Math.min(0.06, Math.abs(springX.velocity.value) * 0.00014);
  return {
    opacity: thumbReady.value ? "1" : "0",
    width: `${springW.value.value.toFixed(2)}px`,
    transform: `translate(${springX.value.value.toFixed(2)}px, 0) scaleX(${stretch.toFixed(3)})`,
  };
});

const updateThumb = (immediate = false) => {
  const el = itemEls.get(props.modelValue) ?? null;
  if (!el) {
    thumbReady.value = false;
    return;
  }
  if (immediate || !thumbReady.value) {
    springX.jump(el.offsetLeft);
    springW.jump(el.offsetWidth);
    thumbReady.value = true;
  } else {
    springX.set(el.offsetLeft);
    springW.set(el.offsetWidth);
  }
};

onMounted(() => {
  nextTick(() => updateThumb(true));
  if (typeof ResizeObserver !== "undefined" && rootRef.value) {
    ro = new ResizeObserver(() => {
      if (roRaf) return;
      roRaf = requestAnimationFrame(() => {
        roRaf = 0;
        updateThumb(true);
      });
    });
    ro.observe(rootRef.value);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  itemEls.clear();
  if (roRaf) {
    cancelAnimationFrame(roRaf);
    roRaf = 0;
  }
});

watch(
  () => [props.modelValue, props.size, props.fullWidth, props.options.map((o) => `${o.value}:${o.label}`).join("|")],
  () => nextTick(() => updateThumb(false)),
);

const select = (option: ZSegmentedOption) => {
  if (props.disabled || option.disabled) return;
  if (option.value === props.modelValue) return;
  emit("update:modelValue", option.value);
  emit("change", option.value);
};

const onKeyDown = (e: KeyboardEvent, idx: number) => {
  if (props.disabled) return;
  const enabled = props.options
    .map((option, i) => ({ option, i }))
    .filter(({ option }) => !option.disabled);
  if (enabled.length === 0) return;

  const pos = enabled.findIndex(({ i }) => i === idx);
  let target = -1;
  if (e.key === "ArrowRight") target = (pos + 1) % enabled.length;
  else if (e.key === "ArrowLeft") target = (pos - 1 + enabled.length) % enabled.length;
  else if (e.key === "Home") target = 0;
  else if (e.key === "End") target = enabled.length - 1;
  else return;

  e.preventDefault();
  const next = enabled[target];
  itemEls.get(next.option.value)?.focus();
  select(next.option);
};
</script>

<template>
  <div
    ref="rootRef"
    class="zgy-segmented"
    :class="[
      `zgy-segmented--${size}`,
      {
        'zgy-segmented--full': fullWidth,
        'zgy-segmented--disabled': disabled,
      },
    ]"
    role="radiogroup"
    :aria-label="ariaLabel"
    :aria-disabled="disabled ? 'true' : undefined"
  >
    <span
      class="zgy-segmented__thumb"
      :class="{ 'zgy-segmented__thumb--ready': thumbReady }"
      :style="thumbStyle"
      aria-hidden="true"
    />
    <button
      v-for="(option, idx) in options"
      :key="option.value"
      :ref="(el) => setItemRef(option.value, el)"
      type="button"
      role="radio"
      class="zgy-segmented__item"
      :class="{
        'zgy-segmented__item--active': option.value === modelValue,
      }"
      :aria-checked="option.value === modelValue ? 'true' : 'false'"
      :tabindex="idx === focusableIdx ? 0 : -1"
      :disabled="disabled || option.disabled"
      @click="select(option)"
      @keydown="onKeyDown($event, idx)"
    >
      <ZIcon v-if="option.icon" :name="option.icon" :size="size === 'sm' ? 12 : 14" />
      <span class="zgy-segmented__label">{{ option.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.zgy-segmented {
  position: relative;
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  box-sizing: border-box;
  padding: 2px;
  gap: 2px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  user-select: none;
  overflow-x: auto;
  scrollbar-width: none;
}

.zgy-segmented::-webkit-scrollbar {
  display: none;
}

.zgy-segmented--full {
  display: flex;
  width: 100%;
}

.zgy-segmented--sm {
  height: 28px;
}

.zgy-segmented--md {
  height: var(--zgy-ctrl-h-md);
}

.zgy-segmented--disabled {
  opacity: 0.6;
}

.zgy-segmented__thumb {
  position: absolute;
  top: 2px;
  bottom: 2px;
  left: 0;
  z-index: 0;
  border-radius: max(4px, calc(var(--zgy-r-control) - 2px));
  background: var(--zgy-surface);
  border: 1px solid var(--zgy-soft-border);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.14);
  pointer-events: none;
  transform-origin: left center;
}

.zgy-segmented__item {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  height: 100%;
  min-width: 0;
  padding: 0 11px;
  border: 0;
  border-radius: max(4px, calc(var(--zgy-r-control) - 2px));
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-segmented--sm .zgy-segmented__item {
  padding: 0 8px;
  font-size: var(--zgy-fs-caption);
}

.zgy-segmented--full .zgy-segmented__item {
  flex: 1 1 0;
}

.zgy-segmented__item:hover:not(:disabled):not(.zgy-segmented__item--active) {
  color: var(--zgy-text);
}

.zgy-segmented__item--active {
  color: var(--zgy-text);
  font-weight: 600;
}

.zgy-segmented__item:disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-segmented__label {
  overflow: hidden;
  text-overflow: ellipsis;
}

[data-zgy-motion="reduced"] .zgy-segmented__item,
[data-zgy-quality="minimal"] .zgy-segmented__item {
  transition: none;
}
</style>
