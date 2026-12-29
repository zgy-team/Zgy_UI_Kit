<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { useDismiss } from "../composables/useDismiss";
import { useZgyId } from "../composables/useId";
import { usePortalAttrs } from "../composables/useZgyTheme";
import ZIcon from "./ZIcon.vue";

export interface ZSelectOption {
  value: string | number;
  label: string;
  description?: string;
  disabled?: boolean;
  group?: string;
}

export interface ZSelectProps {
  modelValue: string | number | null | undefined;
  options: ZSelectOption[];
  placeholder?: string;
  disabled?: boolean;
  searchable?: boolean;
  searchPlaceholder?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSelectProps>(), {
  placeholder: "Select…",
  disabled: false,
  searchable: false,
  searchPlaceholder: "Filter options…",
  ariaLabel: "Select option",
});

const emit = defineEmits<{
  "update:modelValue": [value: string | number];
  change: [value: string | number];
}>();

const listId = useZgyId("zgy-listbox");
const portalAttrs = usePortalAttrs();
const triggerRef = ref<HTMLButtonElement | null>(null);
const popoverRef = ref<HTMLElement | null>(null);
const searchRef = ref<HTMLInputElement | null>(null);
const open = ref(false);
const query = ref("");
const activeIndex = ref(-1);
const popoverStyle = ref<Record<string, string>>({});

const selectedOption = computed(() =>
  props.options.find((opt) => opt.value === props.modelValue) ?? null,
);

const filteredOptions = computed(() => {
  const q = query.value.trim().toLowerCase();
  if (!q) return props.options;
  return props.options.filter(
    (opt) =>
      opt.label.toLowerCase().includes(q) ||
      (opt.description && opt.description.toLowerCase().includes(q)),
  );
});

const position = () => {
  const el = triggerRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  const estHeight = Math.min(260, filteredOptions.value.length * 34 + (props.searchable ? 42 : 12));
  const openUp = r.bottom + estHeight > window.innerHeight - 12 && r.top > estHeight;
  popoverStyle.value = {
    width: `${Math.max(140, r.width)}px`,
    left: `${Math.max(8, Math.min(window.innerWidth - Math.max(140, r.width) - 8, r.left))}px`,
    top: openUp ? `${Math.max(8, r.top - estHeight - 4)}px` : `${r.bottom + 4}px`,
  };
};

const close = () => {
  open.value = false;
  query.value = "";
  activeIndex.value = -1;
};

const openMenu = () => {
  if (props.disabled) return;
  open.value = true;
  const idx = filteredOptions.value.findIndex((o) => o.value === props.modelValue && !o.disabled);
  activeIndex.value = idx >= 0 ? idx : filteredOptions.value.findIndex((o) => !o.disabled);
  nextTick(() => {
    position();
    if (props.searchable) searchRef.value?.focus();
  });
};

const toggle = () => {
  if (open.value) close();
  else openMenu();
};

const pick = (opt: ZSelectOption) => {
  if (opt.disabled) return;
  emit("update:modelValue", opt.value);
  emit("change", opt.value);
  close();
  triggerRef.value?.focus();
};

const moveActive = (delta: 1 | -1) => {
  const list = filteredOptions.value;
  if (list.length === 0) return;
  let idx = activeIndex.value;
  for (let i = 0; i < list.length; i += 1) {
    idx = (idx + delta + list.length) % list.length;
    if (!list[idx].disabled) {
      activeIndex.value = idx;
      return;
    }
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled) return;
  if (e.key === "ArrowDown") {
    e.preventDefault();
    if (!open.value) openMenu();
    else moveActive(1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    if (!open.value) openMenu();
    else moveActive(-1);
  } else if (e.key === "Enter" || (e.key === " " && !props.searchable)) {
    if (open.value) {
      e.preventDefault();
      const target = filteredOptions.value[activeIndex.value];
      if (target) pick(target);
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openMenu();
    }
  } else if (e.key === "Escape" && open.value) {
    e.preventDefault();
    close();
    triggerRef.value?.focus();
  }
};

useDismiss(open, () => [triggerRef.value, popoverRef.value], close);
</script>

<template>
  <button
    ref="triggerRef"
    type="button"
    role="combobox"
    class="zgy-select"
    :class="{ 'zgy-select--open': open, 'zgy-select--disabled': disabled }"
    :aria-label="ariaLabel"
    :aria-expanded="open ? 'true' : 'false'"
    :aria-controls="listId"
    aria-haspopup="listbox"
    :disabled="disabled"
    @click="toggle"
    @keydown="onKeyDown"
  >
    <span class="zgy-select__value" :class="{ 'zgy-select__placeholder': !selectedOption }">
      {{ selectedOption ? selectedOption.label : placeholder }}
    </span>
    <ZIcon name="chevron-down" :size="13" class="zgy-select__caret" />
  </button>
  <Teleport to="body">
    <Transition name="zgy-pop">
      <div
        v-if="open"
        ref="popoverRef"
        class="zgy-select__popover zgy-overlay-surface"
        v-bind="portalAttrs"
        :style="popoverStyle"
        @keydown="onKeyDown"
      >
      <div v-if="searchable" class="zgy-select__search">
        <ZIcon name="search" :size="13" />
        <input
          ref="searchRef"
          v-model="query"
          class="zgy-select__search-input"
          type="text"
          :placeholder="searchPlaceholder"
          aria-label="Filter options"
        />
      </div>
      <div :id="listId" role="listbox" class="zgy-select__list">
        <button
          v-for="(opt, idx) in filteredOptions"
          :key="String(opt.value)"
          type="button"
          role="option"
          class="zgy-select__option"
          :class="{
            'zgy-select__option--selected': opt.value === modelValue,
            'zgy-select__option--active': idx === activeIndex,
            'zgy-select__option--disabled': opt.disabled,
          }"
          :aria-selected="opt.value === modelValue ? 'true' : 'false'"
          :disabled="opt.disabled"
          @pointerenter="activeIndex = idx"
          @click="pick(opt)"
        >
          <span class="zgy-select__option-text">
            <span>{{ opt.label }}</span>
            <span v-if="opt.description" class="zgy-select__option-desc">{{ opt.description }}</span>
          </span>
          <ZIcon v-if="opt.value === modelValue" name="check" :size="13" class="zgy-select__check" />
        </button>
        <div v-if="filteredOptions.length === 0" class="zgy-select__empty">No matches</div>
      </div>
    </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-select {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-md);
  width: 100%;
  min-height: var(--zgy-h-sm);
  padding: 0 var(--zgy-ctrl-field-pad-x);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  text-align: left;
  cursor: pointer;
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-select:hover:not(:disabled),
.zgy-select--open {
  border-color: var(--zgy-highlight);
}

.zgy-select--disabled {
  background: var(--zgy-surface);
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-select__value {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-select__placeholder {
  color: var(--zgy-subtle);
}

.zgy-select__caret {
  color: var(--zgy-muted);
  flex-shrink: 0;
  transition: transform var(--zgy-dur-selection) var(--zgy-ease-standard);
}

.zgy-select--open .zgy-select__caret {
  transform: rotate(180deg);
}

.zgy-select__popover {
  position: fixed;
  z-index: var(--zgy-z-dropdown);
  display: flex;
  flex-direction: column;
  padding: var(--zgy-sp-xs);
  border-radius: var(--zgy-r-lg);
  max-height: 264px;
}

.zgy-select__search {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  padding: 5px 8px;
  margin-bottom: var(--zgy-sp-xs);
  border-radius: var(--zgy-r-sm);
  background: var(--zgy-input);
  border: 1px solid var(--zgy-soft-border);
  color: var(--zgy-muted);
}

.zgy-select__search-input {
  flex: 1 1 auto;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
}

.zgy-select__list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  overflow-y: auto;
}

.zgy-select__option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-sm);
  width: 100%;
  padding: 6px 9px;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  text-align: left;
  cursor: pointer;
}

.zgy-select__option--active:not(:disabled) {
  background: var(--zgy-control-hover);
}

.zgy-select__option--selected:not(:disabled) {
  background: var(--zgy-selected);
}

.zgy-select__option--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-select__option-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.zgy-select__option-desc {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
}

.zgy-select__check {
  color: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-select__empty {
  padding: 12px;
  text-align: center;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-subtle);
}
</style>
