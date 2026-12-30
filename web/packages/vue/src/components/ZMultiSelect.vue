<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useDismiss } from "../composables/useDismiss";
import { useZgyId } from "../composables/useId";
import { syncPortalElementAttrs, useOverlayZIndex, usePortalAttrs } from "../composables/useZgyTheme";
import ZIcon from "./ZIcon.vue";
import type { ZSelectOption } from "./ZSelect.vue";

export interface ZMultiSelectProps {
  modelValue: Array<string | number>;
  options: ZSelectOption[];
  placeholder?: string;
  searchable?: boolean;
  clearable?: boolean;
  maxVisibleTags?: number;
  disabled?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZMultiSelectProps>(), {
  placeholder: "Select options…",
  searchable: true,
  clearable: true,
  maxVisibleTags: 3,
  disabled: false,
  ariaLabel: "Multi select",
});

const emit = defineEmits<{
  "update:modelValue": [values: Array<string | number>];
  change: [values: Array<string | number>];
}>();

const listId = useZgyId("zgy-multilist");
const portalAttrs = usePortalAttrs();
const overlayZ = useOverlayZIndex();
const triggerRef = ref<HTMLElement | null>(null);
const popoverRef = ref<HTMLElement | null>(null);
const searchRef = ref<HTMLInputElement | null>(null);
const open = ref(false);
const query = ref("");
const activeIndex = ref(-1);
const popoverStyle = ref<Record<string, string>>({});

const selectedSet = computed(() => new Set(props.modelValue));
const selectedOptions = computed(() =>
  props.modelValue
    .map((val) => props.options.find((o) => o.value === val))
    .filter((o): o is ZSelectOption => Boolean(o)),
);
const visibleSelected = computed(() => selectedOptions.value.slice(0, props.maxVisibleTags));
const hiddenCount = computed(() => Math.max(0, selectedOptions.value.length - visibleSelected.value.length));

const filteredOptions = computed(() => {
  const q = query.value.trim().toLowerCase();
  if (!q) return props.options;
  return props.options.filter(
    (opt) =>
      opt.label.toLowerCase().includes(q) ||
      (opt.description && opt.description.toLowerCase().includes(q)) ||
      (opt.group && opt.group.toLowerCase().includes(q)),
  );
});

const positionPopover = () => {
  const trigger = triggerRef.value;
  if (!trigger) return;
  const r = trigger.getBoundingClientRect();
  const minW = Math.max(r.width, 200);
  const maxH = 260;
  const spaceBelow = window.innerHeight - r.bottom - 12;
  const openUp = spaceBelow < 180 && r.top > spaceBelow;
  popoverStyle.value = {
    zIndex: String(overlayZ.value),
    minWidth: `${Math.min(minW, window.innerWidth - 16)}px`,
    maxHeight: `${maxH}px`,
    left: `${Math.max(8, Math.min(window.innerWidth - minW - 8, r.left))}px`,
    ...(openUp
      ? { bottom: `${window.innerHeight - r.top + 6}px`, top: "auto" }
      : { top: `${r.bottom + 6}px`, bottom: "auto" }),
  };
};

const closePopover = () => {
  open.value = false;
  query.value = "";
  activeIndex.value = -1;
};

const toggleOpen = () => {
  if (props.disabled) return;
  if (open.value) {
    closePopover();
    return;
  }
  open.value = true;
  positionPopover();
  nextTick(() => {
    positionPopover();
    if (props.searchable) searchRef.value?.focus();
    activeIndex.value = filteredOptions.value.findIndex((o) => !o.disabled);
  });
};

const toggleOption = (opt: ZSelectOption) => {
  if (props.disabled || opt.disabled) return;
  const next = selectedSet.value.has(opt.value)
    ? props.modelValue.filter((v) => v !== opt.value)
    : [...props.modelValue, opt.value];
  emit("update:modelValue", next);
  emit("change", next);
};

const removeValue = (val: string | number) => {
  if (props.disabled) return;
  const next = props.modelValue.filter((v) => v !== val);
  emit("update:modelValue", next);
  emit("change", next);
};

const clearAll = () => {
  if (props.disabled || props.modelValue.length === 0) return;
  emit("update:modelValue", []);
  emit("change", []);
};

const moveActive = (delta: 1 | -1) => {
  const opts = filteredOptions.value;
  if (opts.length === 0) return;
  let idx = activeIndex.value;
  for (let step = 0; step < opts.length; step += 1) {
    idx = (idx + delta + opts.length) % opts.length;
    if (!opts[idx].disabled) {
      activeIndex.value = idx;
      return;
    }
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled) return;
  const target = e.target as HTMLElement | null;
  if (
    target &&
    target !== triggerRef.value &&
    target.closest?.(".zgy-multiselect__chip-x, .zgy-multiselect__clear")
  ) {
    return;
  }
  if (e.key === "ArrowDown") {
    e.preventDefault();
    if (!open.value) toggleOpen();
    else moveActive(1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    if (!open.value) toggleOpen();
    else moveActive(-1);
  } else if (e.key === "Enter" || e.key === " ") {
    if (!open.value) {
      e.preventDefault();
      toggleOpen();
    } else if (e.key === "Enter" && activeIndex.value >= 0) {
      e.preventDefault();
      const opt = filteredOptions.value[activeIndex.value];
      if (opt) toggleOption(opt);
    } else if (e.key === " " && !props.searchable && activeIndex.value >= 0) {
      e.preventDefault();
      const opt = filteredOptions.value[activeIndex.value];
      if (opt) toggleOption(opt);
    }
  } else if (e.key === "Escape" && open.value) {
    e.preventDefault();
    e.stopPropagation();
    closePopover();
    triggerRef.value?.focus();
  }
};

watch(query, () => {
  activeIndex.value = filteredOptions.value.findIndex((o) => !o.disabled);
});

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled && open.value) closePopover();
  },
);

useDismiss(open, () => [triggerRef.value, popoverRef.value], closePopover);

onBeforeUnmount(() => {
  closePopover();
});
</script>

<template>
  <div class="zgy-multiselect">
    <div
      ref="triggerRef"
      role="combobox"
      class="zgy-multiselect__trigger"
      :class="{
        'zgy-multiselect__trigger--open': open,
        'zgy-multiselect__trigger--disabled': disabled,
      }"
      :tabindex="disabled ? -1 : 0"
      :aria-label="ariaLabel"
      :aria-expanded="open ? 'true' : 'false'"
      :aria-controls="listId"
      :aria-disabled="disabled ? 'true' : undefined"
      @click="toggleOpen"
      @keydown="onKeyDown"
    >
      <div class="zgy-multiselect__values">
        <span v-if="selectedOptions.length === 0" class="zgy-multiselect__placeholder">
          {{ placeholder }}
        </span>
        <span
          v-for="opt in visibleSelected"
          :key="opt.value"
          class="zgy-multiselect__chip"
        >
          <span class="zgy-multiselect__chip-label">{{ opt.label }}</span>
          <button
            v-if="!disabled"
            type="button"
            class="zgy-multiselect__chip-x"
            :aria-label="`Remove ${opt.label}`"
            @click.stop="removeValue(opt.value)"
            @keydown.stop
          >
            <ZIcon name="close" :size="9" />
          </button>
        </span>
        <span v-if="hiddenCount > 0" class="zgy-multiselect__more">+{{ hiddenCount }}</span>
      </div>
      <div class="zgy-multiselect__actions">
        <button
          v-if="clearable && modelValue.length > 0 && !disabled"
          type="button"
          class="zgy-multiselect__clear"
          aria-label="Clear selection"
          @click.stop="clearAll"
          @keydown.stop
        >
          <ZIcon name="close" :size="11" />
        </button>
        <ZIcon name="chevron-down" :size="13" class="zgy-multiselect__chevron" />
      </div>
    </div>

    <Teleport to="body">
      <Transition name="zgy-pop" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
        <div
          v-if="open"
          ref="popoverRef"
          class="zgy-multiselect__popover zgy-overlay-surface"
          v-bind="portalAttrs"
          :style="popoverStyle"
          @keydown="onKeyDown"
        >
          <div v-if="searchable" class="zgy-multiselect__search-wrap">
            <input
              ref="searchRef"
              v-model="query"
              type="text"
              class="zgy-multiselect__search"
              placeholder="Filter options…"
              aria-label="Filter multi-select options"
            />
          </div>
          <div :id="listId" role="listbox" aria-multiselectable="true" class="zgy-multiselect__list">
            <button
              v-for="(opt, idx) in filteredOptions"
              :key="opt.value"
              type="button"
              role="option"
              class="zgy-multiselect__option"
              :class="{
                'zgy-multiselect__option--selected': selectedSet.has(opt.value),
                'zgy-multiselect__option--active': idx === activeIndex,
                'zgy-multiselect__option--disabled': opt.disabled,
              }"
              :aria-selected="selectedSet.has(opt.value) ? 'true' : 'false'"
              :disabled="opt.disabled"
              @click="toggleOption(opt)"
              @focus="!opt.disabled && (activeIndex = idx)"
              @pointerenter="!opt.disabled && (activeIndex = idx)"
            >
              <span class="zgy-multiselect__check" aria-hidden="true">
                <ZIcon v-if="selectedSet.has(opt.value)" name="check" :size="11" />
              </span>
              <span class="zgy-multiselect__opt-label">{{ opt.label }}</span>
            </button>
            <div v-if="filteredOptions.length === 0" class="zgy-multiselect__empty">
              No matching options
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.zgy-multiselect {
  position: relative;
  display: inline-flex;
  width: 100%;
  min-width: 0;
}

.zgy-multiselect__trigger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  width: 100%;
  min-height: 32px;
  padding: 4px 8px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  cursor: pointer;
  outline: none;
  box-sizing: border-box;
}

.zgy-multiselect__trigger:focus-visible,
.zgy-multiselect__trigger--open {
  border-color: var(--zgy-accent);
}

.zgy-multiselect__trigger--disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.zgy-multiselect__values {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  flex: 1 1 auto;
  min-width: 0;
}

.zgy-multiselect__placeholder {
  font-size: var(--zgy-fs-small);
  color: var(--zgy-subtle);
}

.zgy-multiselect__chip,
.zgy-multiselect__more {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 20px;
  padding: 0 5px 0 7px;
  border-radius: var(--zgy-r-pill);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-text);
}

.zgy-multiselect__more {
  padding: 0 6px;
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}

.zgy-multiselect__chip-label {
  max-width: 110px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-multiselect__chip-x,
.zgy-multiselect__clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-multiselect__chip-x:hover,
.zgy-multiselect__clear:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-multiselect__actions {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.zgy-multiselect__chevron {
  color: var(--zgy-muted);
}

.zgy-multiselect__popover {
  position: fixed;
  z-index: var(--zgy-z-dropdown);
  display: flex;
  flex-direction: column;
  padding: 6px;
  border-radius: var(--zgy-r-panel);
  overflow: hidden;
}

.zgy-multiselect__search-wrap {
  padding-bottom: 6px;
}

.zgy-multiselect__search {
  width: 100%;
  box-sizing: border-box;
  height: 28px;
  padding: 0 8px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  outline: none;
}

.zgy-multiselect__list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow-y: auto;
  max-height: 200px;
}

.zgy-multiselect__option {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 6px 8px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  text-align: left;
  cursor: pointer;
}

.zgy-multiselect__option--active:not(:disabled) {
  background: var(--zgy-control-hover);
}

.zgy-multiselect__option--selected {
  font-weight: 500;
}

.zgy-multiselect__option--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-multiselect__check {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  border-radius: 4px;
  border: 1px solid var(--zgy-soft-border);
  color: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-multiselect__option--selected .zgy-multiselect__check {
  border-color: var(--zgy-accent);
  background: var(--zgy-selected);
}

.zgy-multiselect__empty {
  padding: 10px 8px;
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  text-align: center;
}
</style>
