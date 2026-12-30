<script setup lang="ts" generic="T extends Record<string, any>">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import ZEmptyState from "./ZEmptyState.vue";

export interface ZVirtualGridProps<Item extends Record<string, any> = Record<string, any>> {
  items: Item[];
  itemKey?: string | ((item: Item, index: number) => string | number);
  minColumnWidth?: number;
  itemHeight?: number;
  gap?: number;
  height?: number | string;
  overscan?: number;
  selectedKey?: string | number | null;
  multiple?: boolean;
  selectedKeys?: Array<string | number>;
  emptyTitle?: string;
  emptyDescription?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZVirtualGridProps<T>>(), {
  itemKey: "id",
  minColumnWidth: 156,
  itemHeight: 164,
  gap: 10,
  height: 320,
  overscan: 2,
  selectedKey: null,
  multiple: false,
  selectedKeys: () => [],
  emptyTitle: "No assets",
  emptyDescription: undefined,
  ariaLabel: "Asset grid",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string | number | null];
  "update:selectedKeys": [keys: Array<string | number>];
  select: [item: T, index: number];
  activate: [item: T, index: number];
}>();

const viewportRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);
const measuredWidth = ref(640);
const measuredHeight = ref<number>(typeof props.height === "number" ? props.height : 320);
let lastAnchorIndex = -1;
let ro: ResizeObserver | null = null;
let sizeRaf = 0;
let pendingWidth = 640;
let pendingHeight = measuredHeight.value;
let scrollRaf = 0;
let pendingScrollTop = 0;

onMounted(() => {
  const el = viewportRef.value;
  if (el) {
    if (el.clientWidth > 0) measuredWidth.value = pendingWidth = el.clientWidth;
    if (el.clientHeight > 0) measuredHeight.value = pendingHeight = el.clientHeight;
  }
  if (typeof ResizeObserver !== "undefined" && el) {
    ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) pendingWidth = entry.contentRect.width;
        if (entry.contentRect.height > 0) pendingHeight = entry.contentRect.height;
      }
      if (!sizeRaf) {
        sizeRaf = requestAnimationFrame(() => {
          sizeRaf = 0;
          measuredWidth.value = pendingWidth;
          measuredHeight.value = pendingHeight;
        });
      }
    });
    ro.observe(el);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  if (sizeRaf) {
    cancelAnimationFrame(sizeRaf);
    sizeRaf = 0;
  }
  if (scrollRaf) {
    cancelAnimationFrame(scrollRaf);
    scrollRaf = 0;
  }
});

const numericHeight = computed(() =>
  typeof props.height === "number" ? props.height : measuredHeight.value,
);

const columnCount = computed(() => {
  const innerWidth = Math.max(props.minColumnWidth, measuredWidth.value - props.gap * 2);
  return Math.max(1, Math.floor((innerWidth + props.gap) / (props.minColumnWidth + props.gap)));
});

const rowPitch = computed(() => props.itemHeight + props.gap);

const rowCount = computed(() =>
  props.items.length === 0 ? 0 : Math.ceil(props.items.length / columnCount.value),
);

const totalHeight = computed(() =>
  rowCount.value === 0
    ? 0
    : rowCount.value * props.itemHeight + (rowCount.value + 1) * props.gap,
);

const rowWindow = computed(() => {
  const totalRows = rowCount.value;
  if (totalRows === 0) return { startRow: 0, endRow: 0 };
  const maxScroll = Math.max(0, totalHeight.value - numericHeight.value);
  const effectiveScroll = Math.max(0, Math.min(scrollTop.value, maxScroll));
  const visibleRows = Math.ceil(numericHeight.value / rowPitch.value);
  const startRow = Math.max(0, Math.floor(Math.max(0, effectiveScroll - props.gap) / rowPitch.value) - props.overscan);
  const endRow = Math.min(totalRows, startRow + visibleRows + props.overscan * 2);
  return { startRow, endRow };
});

watch(totalHeight, (nextTotal) => {
  const maxScroll = Math.max(0, nextTotal - numericHeight.value);
  if (scrollTop.value > maxScroll) {
    scrollTop.value = maxScroll;
    pendingScrollTop = maxScroll;
    if (viewportRef.value) viewportRef.value.scrollTop = maxScroll;
  }
});

watch(
  () => props.height,
  (nextHeight) => {
    if (typeof nextHeight === "number") {
      measuredHeight.value = nextHeight;
      pendingHeight = nextHeight;
    }
  },
);

const resolveKey = (item: T, index: number): string | number => {
  if (typeof props.itemKey === "function") return props.itemKey(item, index);
  const v = item?.[props.itemKey];
  return v !== undefined && v !== null ? v : index;
};

const selectedSet = computed(() => {
  if (props.multiple) {
    return new Set<string | number>(props.selectedKeys);
  }
  const set = new Set<string | number>();
  if (props.selectedKey !== null && props.selectedKey !== undefined) {
    set.add(props.selectedKey);
  }
  return set;
});

const visibleItems = computed(() => {
  const { startRow, endRow } = rowWindow.value;
  const cols = columnCount.value;
  const startIdx = startRow * cols;
  const endIdx = Math.min(props.items.length, endRow * cols);
  return props.items.slice(startIdx, endIdx).map((item, offset) => {
    const index = startIdx + offset;
    const key = resolveKey(item, index);
    return { item, index, key, selected: selectedSet.value.has(key) };
  });
});

const offsetY = computed(() => rowWindow.value.startRow * rowPitch.value + props.gap);

const windowStyle = computed(() => ({
  transform: `translate3d(0, ${offsetY.value}px, 0)`,
  gridTemplateColumns: `repeat(${columnCount.value}, minmax(0, 1fr))`,
  gap: `${props.gap}px`,
  padding: `0 ${props.gap}px`,
}));

const viewportStyle = computed(() => ({
  height: typeof props.height === "number" ? `${props.height}px` : props.height,
}));

const onScroll = (e: Event) => {
  const next = (e.target as HTMLElement).scrollTop;
  if (next === pendingScrollTop) return;
  pendingScrollTop = next;
  if (!scrollRaf) {
    scrollTop.value = next;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      if (scrollTop.value !== pendingScrollTop) scrollTop.value = pendingScrollTop;
    });
  }
};

const emitSelection = (index: number, event?: MouseEvent) => {
  const item = props.items[index];
  if (!item) return;
  const key = resolveKey(item, index);
  const prevAnchor = lastAnchorIndex;
  lastAnchorIndex = index;
  if (props.multiple) {
    if (event?.shiftKey && prevAnchor >= 0 && prevAnchor < props.items.length) {
      const a = Math.min(prevAnchor, index);
      const b = Math.max(prevAnchor, index);
      const rangeKeys: Array<string | number> = [];
      for (let i = a; i <= b; i += 1) {
        rangeKeys.push(resolveKey(props.items[i], i));
      }
      lastAnchorIndex = prevAnchor;
      emit("update:selectedKeys", rangeKeys);
      emit("update:selectedKey", key);
    } else if (event && (event.ctrlKey || event.metaKey)) {
      const next = new Set(props.selectedKeys);
      const removed = next.has(key);
      if (removed) next.delete(key);
      else next.add(key);
      const nextArr = [...next];
      emit("update:selectedKeys", nextArr);
      emit("update:selectedKey", removed ? (nextArr.length > 0 ? nextArr[nextArr.length - 1] : null) : key);
    } else {
      emit("update:selectedKeys", [key]);
      emit("update:selectedKey", key);
    }
  } else {
    emit("update:selectedKey", key);
  }
  emit("select", item, index);
};

const activateIndex = (index: number) => {
  const item = props.items[index];
  if (!item) return;
  emit("activate", item, index);
};

const scrollIndexIntoView = (index: number) => {
  const el = viewportRef.value;
  if (!el) return;
  const row = Math.floor(index / columnCount.value);
  const top = props.gap + row * rowPitch.value;
  const bottom = top + props.itemHeight;
  if (top < el.scrollTop) {
    el.scrollTop = scrollTop.value = pendingScrollTop = top;
  } else if (bottom > el.scrollTop + numericHeight.value) {
    el.scrollTop = scrollTop.value = pendingScrollTop = Math.max(0, bottom - numericHeight.value + props.gap);
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  const target = e.target as HTMLElement | null;
  if (
    target &&
    target !== viewportRef.value &&
    target.closest?.("button, input, select, textarea, a, [contenteditable]")
  ) {
    return;
  }
  const count = props.items.length;
  if (count === 0) return;
  let current = props.items.findIndex((item, i) => resolveKey(item, i) === props.selectedKey);
  if (current < 0 && props.multiple) {
    if (lastAnchorIndex >= 0 && lastAnchorIndex < count) {
      current = lastAnchorIndex;
    } else if (props.selectedKeys.length > 0) {
      const lastKey = props.selectedKeys[props.selectedKeys.length - 1];
      current = props.items.findIndex((item, i) => resolveKey(item, i) === lastKey);
    }
  }
  if (e.key === "Enter" && current >= 0) {
    e.preventDefault();
    activateIndex(current);
    return;
  }
  const cols = columnCount.value;
  let next = current;
  if (e.key === "ArrowRight") next = current < 0 ? 0 : Math.min(count - 1, current + 1);
  else if (e.key === "ArrowLeft") next = current < 0 ? 0 : Math.max(0, current - 1);
  else if (e.key === "ArrowDown") next = current < 0 ? 0 : Math.min(count - 1, current + cols);
  else if (e.key === "ArrowUp") next = current < 0 ? 0 : Math.max(0, current - cols);
  else if (e.key === "Home") next = 0;
  else if (e.key === "End") next = count - 1;
  else return;
  e.preventDefault();
  emitSelection(next);
  scrollIndexIntoView(next);
};

const defaultLabel = (item: T, key: string | number) =>
  String(item?.label ?? item?.name ?? item?.title ?? key);
</script>

<template>
  <div class="zgy-vgrid">
    <div
      ref="viewportRef"
      class="zgy-vgrid__viewport"
      role="listbox"
      :aria-label="ariaLabel"
      :aria-multiselectable="multiple ? 'true' : undefined"
      tabindex="0"
      :style="viewportStyle"
      @scroll.passive="onScroll"
      @keydown="onKeyDown"
    >
      <div v-if="items.length === 0" class="zgy-vgrid__empty">
        <slot name="empty">
          <ZEmptyState :title="emptyTitle" :description="emptyDescription" />
        </slot>
      </div>
      <div v-else class="zgy-vgrid__spacer" :style="{ height: `${totalHeight}px` }">
        <div class="zgy-vgrid__window" :style="windowStyle">
          <div
            v-for="entry in visibleItems"
            :key="entry.key"
            role="option"
            class="zgy-vgrid__card"
            :class="{ 'zgy-vgrid__card--selected': entry.selected }"
            :style="{ height: `${itemHeight}px` }"
            :aria-selected="entry.selected ? 'true' : 'false'"
            @click="emitSelection(entry.index, $event)"
            @dblclick="activateIndex(entry.index)"
          >
            <slot
              name="item"
              :item="entry.item"
              :index="entry.index"
              :selected="entry.selected"
            >
              <div class="zgy-vgrid__default">
                <span class="zgy-vgrid__default-label">{{ defaultLabel(entry.item, entry.key) }}</span>
              </div>
            </slot>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Performance rule: ZERO per-card backdrop-filter inside ZVirtualGrid. */
.zgy-vgrid {
  display: flex;
  flex-direction: column;
  width: 100%;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  overflow: hidden;
}

.zgy-vgrid__viewport {
  position: relative;
  overflow-y: auto;
  overflow-x: hidden;
  outline: none;
}

.zgy-vgrid__viewport:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--zgy-accent);
}

.zgy-vgrid__empty {
  padding: var(--zgy-sp-lg);
}

.zgy-vgrid__spacer {
  position: relative;
  width: 100%;
}

.zgy-vgrid__window {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  display: grid;
  box-sizing: border-box;
}

.zgy-vgrid__card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-surface);
  color: var(--zgy-text);
  cursor: pointer;
  user-select: none;
  contain: layout style;
  transition: border-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-vgrid__card:hover {
  border-color: var(--zgy-accent);
  background: var(--zgy-control-bg);
}

.zgy-vgrid__card--selected,
.zgy-vgrid__card--selected:hover {
  border-color: var(--zgy-accent);
  background: var(--zgy-selected);
  box-shadow: inset 0 0 0 1px var(--zgy-accent);
}

.zgy-vgrid__default {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: var(--zgy-sp-sm);
  font-size: var(--zgy-fs-small);
  text-align: center;
}

.zgy-vgrid__default-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}
</style>
