<script setup lang="ts">
import { computed, ref } from "vue";

export interface ZRadioOption {
  value: string | number;
  label: string;
  description?: string;
  disabled?: boolean;
}

export interface ZRadioGroupProps {
  modelValue: string | number;
  options: ZRadioOption[];
  orientation?: "vertical" | "horizontal";
  variant?: "default" | "card";
  disabled?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZRadioGroupProps>(), {
  orientation: "vertical",
  variant: "default",
  disabled: false,
  ariaLabel: "Radio group",
});

const emit = defineEmits<{
  "update:modelValue": [value: string | number];
  change: [value: string | number];
}>();

const itemRefs = ref<Array<HTMLButtonElement | null>>([]);

const isOptionDisabled = (opt: ZRadioOption) => props.disabled || Boolean(opt.disabled);

const focusableIdx = computed(() => {
  const matched = props.options.findIndex((o) => o.value === props.modelValue && !isOptionDisabled(o));
  if (matched >= 0) return matched;
  return props.options.findIndex((o) => !isOptionDisabled(o));
});

const select = (opt: ZRadioOption) => {
  if (isOptionDisabled(opt)) return;
  emit("update:modelValue", opt.value);
  emit("change", opt.value);
};

const onKeyDown = (e: KeyboardEvent, idx: number) => {
  const enabled = props.options
    .map((opt, i) => ({ opt, i }))
    .filter(({ opt }) => !isOptionDisabled(opt));
  if (enabled.length === 0) return;

  const pos = enabled.findIndex(({ i }) => i === idx);
  let target = -1;
  if (e.key === "ArrowDown" || e.key === "ArrowRight") {
    target = (pos + 1) % enabled.length;
  } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
    target = (pos - 1 + enabled.length) % enabled.length;
  } else if (e.key === "Home") {
    target = 0;
  } else if (e.key === "End") {
    target = enabled.length - 1;
  } else {
    return;
  }
  e.preventDefault();
  const next = enabled[target];
  itemRefs.value[next.i]?.focus();
  select(next.opt);
};
</script>

<template>
  <div
    role="radiogroup"
    class="zgy-radio-group"
    :class="[`zgy-radio-group--${orientation}`, `zgy-radio-group--${variant}`]"
    :aria-label="ariaLabel"
    :aria-disabled="disabled ? 'true' : undefined"
  >
    <button
      v-for="(opt, idx) in options"
      :key="String(opt.value)"
      :ref="(el) => (itemRefs[idx] = el as HTMLButtonElement | null)"
      type="button"
      role="radio"
      class="zgy-radio"
      :class="{
        'zgy-radio--checked': opt.value === modelValue,
        'zgy-radio--card': variant === 'card',
        'zgy-radio--disabled': isOptionDisabled(opt),
      }"
      :aria-checked="opt.value === modelValue ? 'true' : 'false'"
      :disabled="isOptionDisabled(opt)"
      :tabindex="idx === focusableIdx ? 0 : -1"
      @click="select(opt)"
      @keydown="onKeyDown($event, idx)"
    >
      <span class="zgy-radio__ring" aria-hidden="true">
        <span v-if="opt.value === modelValue" class="zgy-radio__dot" />
      </span>
      <span class="zgy-radio__content">
        <span class="zgy-radio__label">{{ opt.label }}</span>
        <span v-if="opt.description" class="zgy-radio__desc">{{ opt.description }}</span>
      </span>
    </button>
  </div>
</template>

<style scoped>
.zgy-radio-group {
  display: flex;
  gap: var(--zgy-sp-sm);
}

.zgy-radio-group--vertical {
  flex-direction: column;
}

.zgy-radio-group--horizontal {
  flex-direction: row;
  flex-wrap: wrap;
  gap: var(--zgy-sp-lg);
}

.zgy-radio-group--card.zgy-radio-group--horizontal {
  gap: var(--zgy-sp-sm);
}

.zgy-radio {
  display: inline-flex;
  align-items: flex-start;
  gap: var(--zgy-sp-sm);
  padding: 2px 0;
  border: 0;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  text-align: left;
  cursor: pointer;
}

.zgy-radio--card {
  padding: var(--zgy-sp-md) var(--zgy-sp-lg);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  transition:
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-radio--card:hover:not(:disabled) {
  border-color: var(--zgy-highlight);
}

.zgy-radio--card.zgy-radio--checked {
  background: var(--zgy-selected);
  border-color: var(--zgy-highlight);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.zgy-radio--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-radio__ring {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  height: 15px;
  margin-top: 2px;
  flex-shrink: 0;
  border-radius: 50%;
  border: 1px solid var(--zgy-highlight);
  background: var(--zgy-input);
  transition: border-color var(--zgy-dur-press) var(--zgy-ease-standard);
}

.zgy-radio:hover:not(:disabled) .zgy-radio__ring,
.zgy-radio--checked .zgy-radio__ring {
  border-color: var(--zgy-accent);
}

.zgy-radio--disabled .zgy-radio__ring {
  border-color: var(--zgy-soft-border);
  background: var(--zgy-surface);
}

.zgy-radio__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--zgy-accent);
  animation: zgy-radio-pop var(--zgy-dur-selection) var(--zgy-ease-emphasized);
}

.zgy-radio--disabled .zgy-radio__dot {
  background: var(--zgy-disabled);
}

[data-zgy-motion="reduced"] .zgy-radio__dot,
[data-zgy-quality="minimal"] .zgy-radio__dot {
  animation: none;
}

@keyframes zgy-radio-pop {
  from { transform: scale(0.3); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}

.zgy-radio__content {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.zgy-radio__label {
  font-size: var(--zgy-fs-body);
  line-height: 1.35;
}

.zgy-radio__desc {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  line-height: 1.4;
}
</style>
