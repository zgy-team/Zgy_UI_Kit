<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useSpring } from "../composables/useSpring";
import ZIcon from "./ZIcon.vue";

export interface ZSidebarItem {
  id: string;
  label: string;
  icon?: ZgyIconName;
  badge?: string | number;
  disabled?: boolean;
}

export interface ZSidebarProps {
  items: ZSidebarItem[];
  modelValue: string;
  collapseBelow?: number;
  orientation?: "auto" | "vertical" | "horizontal";
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZSidebarProps>(), {
  collapseBelow: 560,
  orientation: "auto",
  ariaLabel: "Sidebar navigation",
});

const emit = defineEmits<{
  "update:modelValue": [id: string];
  select: [id: string];
}>();

const navRef = ref<HTMLElement | null>(null);
const itemRefs = ref<Array<HTMLButtonElement | null>>([]);
const isCompact = ref(false);
const indicatorReady = ref(false);
const focusableIdx = computed(() => {
  const matched = props.items.findIndex((t) => t.id === props.modelValue && !t.disabled);
  if (matched >= 0) return matched;
  return props.items.findIndex((t) => !t.disabled);
});
const indX = useSpring(0, { stiffness: 420, damping: 32 });
const indY = useSpring(0, { stiffness: 420, damping: 32 });
const indW = useSpring(0, { stiffness: 420, damping: 32 });
const indH = useSpring(0, { stiffness: 420, damping: 32 });

const indicatorStyle = computed(() => ({
  opacity: indicatorReady.value ? "1" : "0",
  width: `${indW.value.value.toFixed(2)}px`,
  height: `${indH.value.value.toFixed(2)}px`,
  transform: `translate3d(${indX.value.value.toFixed(2)}px, ${indY.value.value.toFixed(2)}px, 0)`,
}));

const horizontal = computed(
  () => props.orientation === "horizontal" || (props.orientation === "auto" && isCompact.value),
);

let ro: ResizeObserver | null = null;
let roRaf = 0;

const updateIndicator = (immediate = false) => {
  const idx = props.items.findIndex((item) => item.id === props.modelValue);
  const el = idx >= 0 ? itemRefs.value[idx] : null;
  if (!el) {
    indicatorReady.value = false;
    return;
  }
  if (immediate || !indicatorReady.value) {
    indX.jump(el.offsetLeft);
    indY.jump(el.offsetTop);
    indW.jump(el.offsetWidth);
    indH.jump(el.offsetHeight);
    indicatorReady.value = true;
  } else {
    indX.set(el.offsetLeft);
    indY.set(el.offsetTop);
    indW.set(el.offsetWidth);
    indH.set(el.offsetHeight);
  }
};

const checkWidth = (width: number) => {
  isCompact.value = width > 0 && width < props.collapseBelow;
};

onMounted(() => {
  if (typeof ResizeObserver !== "undefined" && navRef.value?.parentElement) {
    const parent = navRef.value.parentElement;
    checkWidth(parent.clientWidth);
    ro = new ResizeObserver((entries) => {
      let nextW = 0;
      for (const entry of entries) nextW = entry.contentRect.width;
      if (roRaf) return;
      roRaf = requestAnimationFrame(() => {
        roRaf = 0;
        checkWidth(nextW || (navRef.value?.parentElement?.clientWidth ?? 0));
        nextTick(() => updateIndicator(true));
      });
    });
    ro.observe(parent);
  }
  nextTick(() => updateIndicator(true));
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  if (roRaf) {
    cancelAnimationFrame(roRaf);
    roRaf = 0;
  }
});

watch(
  () => [props.modelValue, props.items.map((i) => `${i.id}:${i.label}:${i.badge ?? ""}`).join("|"), horizontal.value],
  () => nextTick(() => updateIndicator(false)),
);

const select = (item: ZSidebarItem) => {
  if (item.disabled) return;
  emit("update:modelValue", item.id);
  emit("select", item.id);
};

const onKeyDown = (e: KeyboardEvent, idx: number) => {
  const enabled = props.items
    .map((item, i) => ({ item, i }))
    .filter(({ item }) => !item.disabled);
  if (enabled.length === 0) return;

  const prevKey = horizontal.value ? "ArrowLeft" : "ArrowUp";
  const nextKey = horizontal.value ? "ArrowRight" : "ArrowDown";
  const currentPos = enabled.findIndex(({ i }) => i === idx);
  let targetPos = -1;

  if (e.key === nextKey) targetPos = (currentPos + 1) % enabled.length;
  else if (e.key === prevKey) targetPos = (currentPos - 1 + enabled.length) % enabled.length;
  else if (e.key === "Home") targetPos = 0;
  else if (e.key === "End") targetPos = enabled.length - 1;
  else return;

  e.preventDefault();
  const target = enabled[targetPos];
  itemRefs.value[target.i]?.focus();
  select(target.item);
};
</script>

<template>
  <nav
    ref="navRef"
    class="zgy-sidebar zgy-surface"
    :class="{ 'zgy-sidebar--horizontal': horizontal }"
    :aria-label="ariaLabel"
  >
    <div v-if="$slots.header && !horizontal" class="zgy-sidebar__header">
      <slot name="header" />
    </div>
    <div class="zgy-sidebar__list" role="tablist" :aria-orientation="horizontal ? 'horizontal' : 'vertical'">
      <div
        class="zgy-sidebar__indicator"
        :class="{ 'zgy-sidebar__indicator--ready': indicatorReady }"
        :style="indicatorStyle"
        aria-hidden="true"
      />
      <button
        v-for="(item, idx) in items"
        :key="item.id"
        :ref="(el) => (itemRefs[idx] = el as HTMLButtonElement | null)"
        type="button"
        role="tab"
        class="zgy-sidebar__item"
        :class="{
          'zgy-sidebar__item--active': item.id === modelValue,
          'zgy-sidebar__item--disabled': item.disabled,
        }"
        :aria-selected="item.id === modelValue ? 'true' : 'false'"
        :aria-disabled="item.disabled ? 'true' : undefined"
        :disabled="item.disabled"
        :tabindex="idx === focusableIdx ? 0 : -1"
        @click="select(item)"
        @keydown="onKeyDown($event, idx)"
      >
        <ZIcon v-if="item.icon" :name="item.icon" :size="15" />
        <span class="zgy-sidebar__label">{{ item.label }}</span>
        <span v-if="item.badge !== undefined" class="zgy-sidebar__badge">{{ item.badge }}</span>
      </button>
    </div>
    <div v-if="$slots.footer && !horizontal" class="zgy-sidebar__footer">
      <slot name="footer" />
    </div>
  </nav>
</template>

<style scoped>
.zgy-sidebar {
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-md);
  padding: var(--zgy-sp-lg);
  min-width: 184px;
  flex-shrink: 0;
}

.zgy-sidebar--horizontal {
  box-sizing: border-box;
  flex-direction: row;
  align-items: center;
  min-width: 0;
  width: 100%;
  max-width: 100%;
  padding: var(--zgy-sp-sm);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;
}

.zgy-sidebar--horizontal::-webkit-scrollbar {
  display: none;
}

.zgy-sidebar__header {
  position: relative;
  z-index: 1;
  padding: var(--zgy-sp-xs) var(--zgy-sp-sm);
}

.zgy-sidebar__list {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1 1 auto;
}

.zgy-sidebar--horizontal .zgy-sidebar__list {
  flex-direction: row;
  align-items: center;
  min-width: 0;
  gap: var(--zgy-sp-xs);
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;
}

.zgy-sidebar--horizontal .zgy-sidebar__list::-webkit-scrollbar {
  display: none;
}

.zgy-sidebar__indicator {
  position: absolute;
  top: 0;
  left: 0;
  border-radius: var(--zgy-r-control);
  background: var(--zgy-selected);
  border: 1px solid var(--zgy-soft-border);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
  pointer-events: none;
  will-change: transform, width, height;
  transition: opacity 150ms var(--zgy-ease-smooth);
}

.zgy-sidebar__item {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  width: 100%;
  min-height: var(--zgy-h-md);
  padding: 0 var(--zgy-sp-lg);
  border: 0;
  border-radius: var(--zgy-r-control);
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
  cursor: pointer;
  transition:
    color var(--zgy-dur-hover) var(--zgy-ease-standard),
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-sidebar--horizontal .zgy-sidebar__item {
  width: auto;
  flex-shrink: 0;
  padding: 0 var(--zgy-sp-lg);
}

.zgy-sidebar__item:hover:not(:disabled):not(.zgy-sidebar__item--active) {
  color: var(--zgy-text);
  background: var(--zgy-control-hover);
}

.zgy-sidebar__item--active {
  color: var(--zgy-text);
  font-weight: var(--zgy-fw-section);
}

.zgy-sidebar__item--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-sidebar__label {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-sidebar__badge {
  padding: 1px 6px;
  border-radius: var(--zgy-r-pill);
  background: var(--zgy-control-bg);
  border: 1px solid var(--zgy-soft-border);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  font-variant-numeric: tabular-nums;
}

.zgy-sidebar__footer {
  position: relative;
  z-index: 1;
  padding-top: var(--zgy-sp-sm);
  border-top: 1px solid var(--zgy-hairline);
}
</style>
