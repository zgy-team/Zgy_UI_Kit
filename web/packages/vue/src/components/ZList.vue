<script setup lang="ts" generic="T extends Record<string, any>">
import { computed, ref } from "vue";
import ZEmptyState from "./ZEmptyState.vue";

export interface ZListProps<Item extends Record<string, any> = Record<string, any>> {
  items: Item[];
  itemKey?: string | ((item: Item, index: number) => string | number);
  itemHeight?: number;
  height?: number | string;
  overscan?: number;
  selectedKey?: string | number | null;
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
  emptyTitle: "No items",
  emptyDescription: undefined,
  ariaLabel: "List",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string | number];
  select: [item: T, index: number];
}>();

const viewportRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);

const numericHeight = computed(() =>
  typeof props.height === "number" ? props.height : 320,
);

const totalHeight = computed(() => props.items.length * props.itemHeight);

const windowRange = computed(() => {
  const count = props.items.length;
  if (count === 0) return { start: 0, end: 0 };
  const visible = Math.ceil(numericHeight.value / props.itemHeight);
  const start = Math.max(0, Math.floor(scrollTop.value / props.itemHeight) - props.overscan);
  const end = Math.min(count, start + visible + props.overscan * 2);
  return { start, end };
});

const visibleItems = computed(() => {
  const { start, end } = windowRange.value;
  return props.items.slice(start, end).map((item, offset) => ({
    item,
    index: start + offset,
    key: resolveKey(item, start + offset),
  }));
});

const offsetY = computed(() => windowRange.value.start * props.itemHeight);

const resolveKey = (item: T, index: number): string | number => {
  if (typeof props.itemKey === "function") return props.itemKey(item, index);
  const value = item?.[props.itemKey as string];
  return value !== undefined && value !== null ? value : index;
};

const onScroll = (e: Event) => {
  scrollTop.value = (e.target as HTMLElement).scrollTop;
};

const selectIndex = (index: number) => {
  const item = props.items[index];
  if (!item) return;
  const key = resolveKey(item, index);
  emit("update:selectedKey", key);
  emit("select", item, index);
};

const scrollToIndex = (index: number) => {
  const el = viewportRef.value;
  if (!el) return;
  const top = index * props.itemHeight;
  const bottom = top + props.itemHeight;
  if (top < el.scrollTop) {
    el.scrollTop = top;
    scrollTop.value = top;
  } else if (bottom > el.scrollTop + numericHeight.value) {
    el.scrollTop = bottom - numericHeight.value;
    scrollTop.value = el.scrollTop;
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  const count = props.items.length;
  if (count === 0) return;
  const current = props.items.findIndex((item, i) => resolveKey(item, i) === props.selectedKey);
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
          :class="{ 'zgy-list__row--selected': entry.key === selectedKey }"
          :style="{ height: `${itemHeight}px` }"
          :aria-selected="entry.key === selectedKey ? 'true' : 'false'"
          @click="selectIndex(entry.index)"
        >
          <slot name="item" :item="entry.item" :index="entry.index" :selected="entry.key === selectedKey">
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
