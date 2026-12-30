<script setup lang="ts" generic="T extends Record<string, any>">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import ZEmptyState from "./ZEmptyState.vue";

export interface ZListProps<Item extends Record<string, any> = Record<string, any>> {
  items: Item[];
  itemKey?: string | ((item: Item, index: number) => string | number);
  itemHeight?: number;
  height?: number | string;
  overscan?: number;
  selectedKey?: string | number | null;
  multiple?: boolean;
  selectedKeys?: Array<string | number>;
  emptyTitle?: string;
  emptyDescription?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZListProps<T>>(), {
  itemKey: "id",
  itemHeight: 36,
  height: 320,
  overscan: 6,
  selectedKey: null,
  multiple: false,
  selectedKeys: () => [],
  emptyTitle: "No items",
  emptyDescription: undefined,
  ariaLabel: "List",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string | number];
  "update:selectedKeys": [keys: Array<string | number>];
  select: [item: T, index: number];
  activate: [item: T, index: number];
}>();

const viewportRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);
const measuredHeight = ref<number>(typeof props.height === "number" ? props.height : 320);
let lastAnchorIndex = -1;
let ro: ResizeObserver | null = null;

onMounted(() => {
  if (typeof ResizeObserver !== "undefined" && viewportRef.value) {
    if (viewportRef.value.clientHeight > 0) {
      measuredHeight.value = viewportRef.value.clientHeight;
    }
    ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.height > 0) {
          measuredHeight.value = entry.contentRect.height;
        }
      }
    });
    ro.observe(viewportRef.value);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  if (scrollRaf) {
    cancelAnimationFrame(scrollRaf);
    scrollRaf = 0;
  }
});

const numericHeight = computed(() =>
  typeof props.height === "number" ? props.height : measuredHeight.value,
);

const totalHeight = computed(() => props.items.length * props.itemHeight);

const windowRange = computed(() => {
  const count = props.items.length;
  if (count === 0) return { start: 0, end: 0 };
  const maxScroll = Math.max(0, totalHeight.value - numericHeight.value);
  const effectiveScroll = Math.max(0, Math.min(scrollTop.value, maxScroll));
  const visible = Math.ceil(numericHeight.value / props.itemHeight);
  const start = Math.max(0, Math.floor(effectiveScroll / props.itemHeight) - props.overscan);
  const end = Math.min(count, start + visible + props.overscan * 2);
  return { start, end };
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
  () => props.items,
  () => {
    lastAnchorIndex = -1;
  },
);

const resolveKey = (item: T, index: number): string | number => {
  if (typeof props.itemKey === "function") return props.itemKey(item, index);
  const value = item?.[props.itemKey as string];
  return value !== undefined && value !== null ? value : index;
};

const selectedSet = computed(() => new Set(props.selectedKeys));

const isSelected = (key: string | number) =>
  props.multiple ? selectedSet.value.has(key) : key === props.selectedKey;

const visibleItems = computed(() => {
  const { start, end } = windowRange.value;
  return props.items.slice(start, end).map((item, offset) => {
    const index = start + offset;
    const key = resolveKey(item, index);
    return { item, index, key, selected: isSelected(key) };
  });
});

const offsetY = computed(() => windowRange.value.start * props.itemHeight);

let scrollRaf = 0;
let pendingScrollTop = 0;

const onScroll = (e: Event) => {
  const next = (e.target as HTMLElement).scrollTop;
  pendingScrollTop = next;
  if (!scrollRaf) {
    // Leading-edge flush for zero-latency scrolling; coalesce extra events within same frame.
    scrollTop.value = next;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      if (scrollTop.value !== pendingScrollTop) {
        scrollTop.value = pendingScrollTop;
      }
    });
  }
};

const selectIndex = (index: number, event?: MouseEvent) => {
  const item = props.items[index];
  if (!item) return;
  const key = resolveKey(item, index);

  if (props.multiple) {
    if (event?.shiftKey && lastAnchorIndex >= 0) {
      const from = Math.min(lastAnchorIndex, index);
      const to = Math.max(lastAnchorIndex, index);
      const rangeKeys = props.items.slice(from, to + 1).map((it, o) => resolveKey(it, from + o));
      emit("update:selectedKeys", rangeKeys);
    } else if (event?.ctrlKey || event?.metaKey) {
      const next = new Set(props.selectedKeys);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      emit("update:selectedKeys", Array.from(next));
      lastAnchorIndex = index;
    } else {
      emit("update:selectedKeys", [key]);
      lastAnchorIndex = index;
    }
  } else {
    lastAnchorIndex = index;
  }

  emit("update:selectedKey", key);
  emit("select", item, index);
};

const activateIndex = (index: number) => {
  const item = props.items[index];
  if (!item) return;
  emit("activate", item, index);
};

const scrollToIndex = (index: number) => {
  const el = viewportRef.value;
  if (!el) return;
  const top = index * props.itemHeight;
  const bottom = top + props.itemHeight;
  if (top < el.scrollTop) {
    el.scrollTop = top;
    pendingScrollTop = top;
    scrollTop.value = top;
  } else if (bottom > el.scrollTop + numericHeight.value) {
    const next = bottom - numericHeight.value;
    el.scrollTop = next;
    pendingScrollTop = next;
    scrollTop.value = next;
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  const count = props.items.length;
  if (count === 0) return;
  const activeKey =
    props.selectedKey !== null && props.selectedKey !== undefined
      ? props.selectedKey
      : props.multiple && props.selectedKeys.length > 0
        ? props.selectedKeys[props.selectedKeys.length - 1]
        : null;
  const current =
    activeKey !== null
      ? props.items.findIndex((item, i) => resolveKey(item, i) === activeKey)
      : lastAnchorIndex;
  if (e.key === "Enter" && current >= 0) {
    e.preventDefault();
    activateIndex(current);
    return;
  }
  const page = Math.max(1, Math.floor(numericHeight.value / props.itemHeight));
  let next = current;

  if (e.key === "ArrowDown") next = Math.min(count - 1, current < 0 ? 0 : current + 1);
  else if (e.key === "ArrowUp") next = Math.max(0, current < 0 ? 0 : current - 1);
  else if (e.key === "PageDown") next = Math.min(count - 1, (current < 0 ? 0 : current) + page);
  else if (e.key === "PageUp") next = Math.max(0, (current < 0 ? 0 : current) - page);
  else if (e.key === "Home") next = 0;
  else if (e.key === "End") next = count - 1;
  else return;

  e.preventDefault();
  selectIndex(next);
  scrollToIndex(next);
};

const viewportStyle = computed(() => ({
  height: typeof props.height === "number" ? `${props.height}px` : props.height,
}));

defineExpose({ scrollToIndex, viewportRef, windowRange });
</script>

<template>
  <div
    ref="viewportRef"
    class="zgy-list"
    role="listbox"
    tabindex="0"
    :aria-label="ariaLabel"
    :aria-multiselectable="multiple ? 'true' : undefined"
    :style="viewportStyle"
    @scroll.passive="onScroll"
    @keydown="onKeyDown"
  >
    <div v-if="items.length === 0" class="zgy-list__empty">
      <slot name="empty">
        <ZEmptyState :title="emptyTitle" :description="emptyDescription" />
      </slot>
    </div>
    <div v-else class="zgy-list__spacer" :style="{ height: `${totalHeight}px` }">
      <div class="zgy-list__window" :style="{ transform: `translate3d(0, ${offsetY}px, 0)` }">
        <div
          v-for="entry in visibleItems"
          :key="entry.key"
          role="option"
          class="zgy-list__row"
          :class="{ 'zgy-list__row--selected': entry.selected }"
          :style="{ height: `${itemHeight}px` }"
          :aria-selected="entry.selected ? 'true' : 'false'"
          @click="selectIndex(entry.index, $event)"
          @dblclick="activateIndex(entry.index)"
        >
          <slot name="item" :item="entry.item" :index="entry.index" :selected="entry.selected">
            <span class="zgy-list__fallback">{{ entry.item.label ?? entry.item.title ?? entry.key }}</span>
          </slot>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Performance rule: zero per-row backdrop-filter or heavy shadows inside ZList. */
.zgy-list {
  position: relative;
  overflow-y: auto;
  overflow-x: hidden;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  outline: none;
}

.zgy-list:focus-visible {
  border-color: var(--zgy-accent);
  outline: none;
}

.zgy-list__empty {
  padding: var(--zgy-sp-lg);
}

.zgy-list__spacer {
  position: relative;
  width: 100%;
}

.zgy-list__window {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  will-change: transform;
}

.zgy-list__row {
  display: flex;
  align-items: center;
  padding: 0 var(--zgy-sp-lg);
  border-bottom: 1px solid var(--zgy-hairline);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-body);
  cursor: pointer;
  user-select: none;
  contain: layout style;
}

.zgy-list__row:hover {
  background: var(--zgy-control-bg);
}

.zgy-list__row--selected,
.zgy-list__row--selected:hover {
  background: var(--zgy-selected);
}

.zgy-list__fallback {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
