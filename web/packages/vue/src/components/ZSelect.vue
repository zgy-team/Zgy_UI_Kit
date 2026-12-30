<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useDismiss } from "../composables/useDismiss";
import { useZgyId } from "../composables/useId";
import { syncPortalElementAttrs, useOverlayZIndex, usePortalAttrs } from "../composables/useZgyTheme";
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
  size?: "sm" | "md" | "lg";
  disabled?: boolean;
  clearable?: boolean;
  searchable?: boolean;
  searchPlaceholder?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSelectProps>(), {
  placeholder: "Select…",
  size: "sm",
  disabled: false,
  clearable: false,
  searchable: false,
  searchPlaceholder: "Filter options…",
  ariaLabel: "Select option",
});

const emit = defineEmits<{
  "update:modelValue": [value: string | number | null];
  change: [value: string | number | null];
}>();

const listId = useZgyId("zgy-listbox");
const portalAttrs = usePortalAttrs();
const overlayZ = useOverlayZIndex();
const triggerRef = ref<HTMLButtonElement | null>(null);
const popoverRef = ref<HTMLElement | null>(null);
const searchRef = ref<HTMLInputElement | null>(null);
const open = ref(false);
const query = ref("");
const activeIndex = ref(-1);
const popoverStyle = ref<Record<string, string>>({});

let typeBuffer = "";
let typeTimer: ReturnType<typeof setTimeout> | null = null;

const selectedOption = computed(() =>
  props.options.find((opt) => opt.value === props.modelValue) ?? null,
);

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

const groupedSections = computed(() => {
  const sections: Array<{ group: string | null; items: Array<{ opt: ZSelectOption; flatIdx: number }> }> = [];
  let flatIdx = 0;
  for (const opt of filteredOptions.value) {
    const g = opt.group ?? null;
    let last = sections[sections.length - 1];
    if (!last || last.group !== g) {
      last = { group: g, items: [] };
      sections.push(last);
    }
    last.items.push({ opt, flatIdx });
    flatIdx += 1;
  }
  return sections;
});

const position = () => {
  const el = triggerRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  const estHeight = Math.min(280, filteredOptions.value.length * 34 + (props.searchable ? 42 : 12));
  const openUp = r.bottom + estHeight > window.innerHeight - 12 && r.top > estHeight;
  popoverStyle.value = {
    zIndex: String(overlayZ.value),
    width: `${Math.max(150, r.width)}px`,
    left: `${Math.max(8, Math.min(window.innerWidth - Math.max(150, r.width) - 8, r.left))}px`,
    top: openUp ? `${Math.max(8, r.top - estHeight - 4)}px` : `${r.bottom + 4}px`,
  };
};

const scrollActiveIntoView = () => {
  nextTick(() => {
    const el = popoverRef.value?.querySelector(`[data-opt-idx="${activeIndex.value}"]`) as HTMLElement | null;
    el?.scrollIntoView?.({ block: "nearest" });
  });
};

const close = () => {
  open.value = false;
  query.value = "";
  activeIndex.value = -1;
};

const openMenu = () => {
  if (props.disabled) return;
  position();
  open.value = true;
  const idx = filteredOptions.value.findIndex((o) => o.value === props.modelValue && !o.disabled);
  activeIndex.value = idx >= 0 ? idx : filteredOptions.value.findIndex((o) => !o.disabled);
  nextTick(() => {
    position();
    scrollActiveIntoView();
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

const clearValue = (e: MouseEvent) => {
  e.stopPropagation();
  emit("update:modelValue", null);
  emit("change", null);
};

const moveActive = (delta: 1 | -1) => {
  const list = filteredOptions.value;
  if (list.length === 0) return;
  let idx = activeIndex.value;
  for (let i = 0; i < list.length; i += 1) {
    idx = (idx + delta + list.length) % list.length;
    if (!list[idx].disabled) {
      activeIndex.value = idx;
      scrollActiveIntoView();
      return;
    }
  }
};

const handleTypeAhead = (key: string) => {
  if (props.searchable || key.length !== 1 || !/\S/.test(key)) return;
  typeBuffer += key.toLowerCase();
  if (typeTimer) clearTimeout(typeTimer);
  typeTimer = setTimeout(() => {
    typeBuffer = "";
  }, 550);
  const idx = filteredOptions.value.findIndex(
    (o) => !o.disabled && o.label.toLowerCase().startsWith(typeBuffer),
  );
  if (idx >= 0) {
    activeIndex.value = idx;
    if (!open.value) {
      pick(filteredOptions.value[idx]);
    } else {
      scrollActiveIntoView();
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
  } else if (e.key === "Home" && open.value) {
    e.preventDefault();
    activeIndex.value = filteredOptions.value.findIndex((o) => !o.disabled);
    scrollActiveIntoView();
  } else if (e.key === "End" && open.value) {
    e.preventDefault();
    for (let i = filteredOptions.value.length - 1; i >= 0; i -= 1) {
      if (!filteredOptions.value[i].disabled) {
        activeIndex.value = i;
        scrollActiveIntoView();
        break;
      }
    }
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
  } else if (!e.ctrlKey && !e.metaKey && !e.altKey) {
    handleTypeAhead(e.key);
  }
};

onBeforeUnmount(() => {
  if (typeTimer) clearTimeout(typeTimer);
});

watch(filteredOptions, (list) => {
  if (!open.value) return;
  if (activeIndex.value < 0 || activeIndex.value >= list.length || list[activeIndex.value]?.disabled) {
    activeIndex.value = list.findIndex((o) => !o.disabled);
  }
});

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled && open.value) close();
  },
);

useDismiss(open, () => [triggerRef.value, popoverRef.value], close);
</script>

<template>
  <div class="zgy-select-wrap" :class="{ 'zgy-select-wrap--disabled': disabled }">
    <button
      ref="triggerRef"
      type="button"
      role="combobox"
      class="zgy-select"
      :class="[
        `zgy-select--${size}`,
        {
          'zgy-select--open': open,
          'zgy-select--disabled': disabled,
          'zgy-select--clearable': clearable && selectedOption && !disabled,
        },
      ]"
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
    <button
      v-if="clearable && selectedOption && !disabled"
      type="button"
      class="zgy-select__clear"
      aria-label="Clear selection"
      @click="clearValue"
    >
      <ZIcon name="close" :size="11" />
    </button>
  </div>
  <Teleport to="body">
    <Transition name="zgy-pop" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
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
          <template v-for="(section, sIdx) in groupedSections" :key="section.group ?? `g-${sIdx}`">
            <div v-if="section.group" role="group" :aria-label="section.group" class="zgy-select__group">
              <div class="zgy-select__group-label">{{ section.group }}</div>
              <button
                v-for="entry in section.items"
                :key="String(entry.opt.value)"
                :data-opt-idx="entry.flatIdx"
                type="button"
                role="option"
                class="zgy-select__option"
                :class="{
                  'zgy-select__option--selected': entry.opt.value === modelValue,
                  'zgy-select__option--active': entry.flatIdx === activeIndex,
                  'zgy-select__option--disabled': entry.opt.disabled,
                }"
                :aria-selected="entry.opt.value === modelValue ? 'true' : 'false'"
                :disabled="entry.opt.disabled"
                @pointerenter="activeIndex = entry.flatIdx"
                @click="pick(entry.opt)"
              >
                <span class="zgy-select__option-text">
                  <span>{{ entry.opt.label }}</span>
                  <span v-if="entry.opt.description" class="zgy-select__option-desc">{{ entry.opt.description }}</span>
                </span>
                <ZIcon v-if="entry.opt.value === modelValue" name="check" :size="13" class="zgy-select__check" />
              </button>
            </div>
            <template v-else>
              <button
                v-for="entry in section.items"
                :key="String(entry.opt.value)"
                :data-opt-idx="entry.flatIdx"
                type="button"
                role="option"
                class="zgy-select__option"
                :class="{
                  'zgy-select__option--selected': entry.opt.value === modelValue,
                  'zgy-select__option--active': entry.flatIdx === activeIndex,
                  'zgy-select__option--disabled': entry.opt.disabled,
                }"
                :aria-selected="entry.opt.value === modelValue ? 'true' : 'false'"
                :disabled="entry.opt.disabled"
                @pointerenter="activeIndex = entry.flatIdx"
                @click="pick(entry.opt)"
              >
                <span class="zgy-select__option-text">
                  <span>{{ entry.opt.label }}</span>
                  <span v-if="entry.opt.description" class="zgy-select__option-desc">{{ entry.opt.description }}</span>
                </span>
                <ZIcon v-if="entry.opt.value === modelValue" name="check" :size="13" class="zgy-select__check" />
              </button>
            </template>
          </template>
          <div v-if="filteredOptions.length === 0" class="zgy-select__empty">No matches</div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-select-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 100%;
}

.zgy-select {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-sm);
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

.zgy-select--clearable {
  padding-right: 46px;
}

.zgy-select--md {
  min-height: var(--zgy-h-md);
}

.zgy-select--lg {
  min-height: var(--zgy-h-lg);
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

.zgy-select__controls {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.zgy-select__clear {
  position: absolute;
  right: 26px;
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

.zgy-select__clear:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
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
  max-height: 280px;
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

.zgy-select__group {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 2px;
}

.zgy-select__group-label {
  padding: 4px 9px 2px;
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--zgy-subtle);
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
