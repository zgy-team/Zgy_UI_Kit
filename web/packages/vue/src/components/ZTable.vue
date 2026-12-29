<script setup lang="ts" generic="T extends Record<string, any>">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import ZEmptyState from "./ZEmptyState.vue";
import ZIcon from "./ZIcon.vue";

export interface ZTableColumn {
  key: string;
  label: string;
  width?: string;
  align?: "left" | "center" | "right";
  sortable?: boolean;
}

export interface ZTableProps<Row extends Record<string, any> = Record<string, any>> {
  columns: ZTableColumn[];
  rows: Row[];
  rowKey?: string | ((row: Row, index: number) => string | number);
  rowHeight?: number;
  height?: number | string;
  overscan?: number;
  striped?: boolean;
  selectedKey?: string | number | null;
  emptyTitle?: string;
  emptyDescription?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZTableProps<T>>(), {
  rowKey: "id",
  rowHeight: 34,
  height: 300,
  overscan: 6,
  striped: true,
  selectedKey: null,
  emptyTitle: "No rows",
  emptyDescription: undefined,
  ariaLabel: "Data table",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string | number];
  select: [row: T, index: number];
  activate: [row: T, index: number];
  sort: [payload: { key: string | null; direction: "asc" | "desc" | "none" }];
}>();

const viewportRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);
const measuredHeight = ref<number>(typeof props.height === "number" ? props.height : 300);
const sortKey = ref<string | null>(null);
const sortDir = ref<"asc" | "desc" | "none">("none");
let ro: ResizeObserver | null = null;
let scrollRaf = 0;
let pendingScrollTop = 0;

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

const gridTemplate = computed(() =>
  props.columns.map((c) => c.width || "minmax(100px, 1fr)").join(" "),
);

const toggleSort = (col: ZTableColumn) => {
  if (!col.sortable) return;
  if (sortKey.value !== col.key) {
    sortKey.value = col.key;
    sortDir.value = "asc";
  } else if (sortDir.value === "asc") {
    sortDir.value = "desc";
  } else {
    sortKey.value = null;
    sortDir.value = "none";
  }
  emit("sort", { key: sortKey.value, direction: sortDir.value });
};

const sortedRows = computed(() => {
  if (!sortKey.value || sortDir.value === "none") return props.rows;
  const key = sortKey.value;
  const factor = sortDir.value === "asc" ? 1 : -1;
  return [...props.rows].sort((a, b) => {
    const va = a[key];
    const vb = b[key];
    if (va === vb) return 0;
    if (va === undefined || va === null) return 1;
    if (vb === undefined || vb === null) return -1;
    if (typeof va === "number" && typeof vb === "number") return (va - vb) * factor;
    return String(va).localeCompare(String(vb)) * factor;
  });
});

const resolveKey = (row: T, index: number): string | number => {
  if (typeof props.rowKey === "function") return props.rowKey(row, index);
  const v = row?.[props.rowKey];
  return v !== undefined && v !== null ? v : index;
};

const totalHeight = computed(() => sortedRows.value.length * props.rowHeight);

const windowRange = computed(() => {
  const count = sortedRows.value.length;
  if (count === 0) return { start: 0, end: 0 };
  const visible = Math.ceil(measuredHeight.value / props.rowHeight);
  const start = Math.max(0, Math.floor(scrollTop.value / props.rowHeight) - props.overscan);
  const end = Math.min(count, start + visible + props.overscan * 2);
  return { start, end };
});

const visibleRows = computed(() => {
  const { start, end } = windowRange.value;
  return sortedRows.value.slice(start, end).map((row, offset) => {
    const index = start + offset;
    const key = resolveKey(row, index);
    return { row, index, key, selected: key === props.selectedKey };
  });
});

const offsetY = computed(() => windowRange.value.start * props.rowHeight);

const onScroll = (e: Event) => {
  const next = (e.target as HTMLElement).scrollTop;
  pendingScrollTop = next;
  if (!scrollRaf) {
    scrollTop.value = next;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      if (scrollTop.value !== pendingScrollTop) scrollTop.value = pendingScrollTop;
    });
  }
};

const selectIndex = (index: number) => {
  const row = sortedRows.value[index];
  if (!row) return;
  const key = resolveKey(row, index);
  emit("update:selectedKey", key);
  emit("select", row, index);
};

const activateIndex = (index: number) => {
  const row = sortedRows.value[index];
  if (!row) return;
  emit("activate", row, index);
};

const onKeyDown = (e: KeyboardEvent) => {
  const count = sortedRows.value.length;
  if (count === 0) return;
  const current = sortedRows.value.findIndex((r, i) => resolveKey(r, i) === props.selectedKey);
  if (e.key === "Enter" && current >= 0) {
    e.preventDefault();
    activateIndex(current);
    return;
  }
  let next = current;
  if (e.key === "ArrowDown") next = Math.min(count - 1, current < 0 ? 0 : current + 1);
  else if (e.key === "ArrowUp") next = Math.max(0, current < 0 ? 0 : current - 1);
  else if (e.key === "Home") next = 0;
  else if (e.key === "End") next = count - 1;
  else return;
  e.preventDefault();
  selectIndex(next);
  const el = viewportRef.value;
  if (el) {
    const top = next * props.rowHeight;
    const bottom = top + props.rowHeight;
    if (top < el.scrollTop) el.scrollTop = scrollTop.value = top;
    else if (bottom > el.scrollTop + measuredHeight.value) {
      el.scrollTop = scrollTop.value = bottom - measuredHeight.value;
    }
  }
};

const ariaSortFor = (col: ZTableColumn) => {
  if (!col.sortable) return undefined;
  if (sortKey.value !== col.key || sortDir.value === "none") return "none";
  return sortDir.value === "asc" ? "ascending" : "descending";
};

const viewportStyle = computed(() => ({
  height: typeof props.height === "number" ? `${props.height}px` : props.height,
}));
</script>

<template>
  <div class="zgy-table" role="table" :aria-label="ariaLabel">
    <div class="zgy-table__header" role="row" :style="{ gridTemplateColumns: gridTemplate }">
      <button
        v-for="col in columns"
        :key="col.key"
        type="button"
        role="columnheader"
        class="zgy-table__th"
        :class="[
          `zgy-table__align--${col.align || 'left'}`,
          { 'zgy-table__th--sortable': col.sortable },
        ]"
        :aria-sort="ariaSortFor(col)"
        :disabled="!col.sortable"
        @click="toggleSort(col)"
      >
        <span class="zgy-table__th-label">{{ col.label }}</span>
        <ZIcon
          v-if="col.sortable && sortKey === col.key && sortDir === 'asc'"
          name="chevron-up"
          :size="11"
          class="zgy-table__sort-icon"
        />
        <ZIcon
          v-else-if="col.sortable && sortKey === col.key && sortDir === 'desc'"
          name="chevron-down"
          :size="11"
          class="zgy-table__sort-icon"
        />
      </button>
    </div>

    <div
      ref="viewportRef"
      class="zgy-table__viewport"
      tabindex="0"
      role="rowgroup"
      :style="viewportStyle"
      @scroll.passive="onScroll"
      @keydown="onKeyDown"
    >
      <div v-if="sortedRows.length === 0" class="zgy-table__empty">
        <slot name="empty">
          <ZEmptyState :title="emptyTitle" :description="emptyDescription" />
        </slot>
      </div>
      <div v-else class="zgy-table__spacer" :style="{ height: `${totalHeight}px` }">
        <div class="zgy-table__window" :style="{ transform: `translate3d(0, ${offsetY}px, 0)` }">
          <div
            v-for="entry in visibleRows"
            :key="entry.key"
            role="row"
            class="zgy-table__row"
            :class="{
              'zgy-table__row--striped': striped && entry.index % 2 === 1,
              'zgy-table__row--selected': entry.selected,
            }"
            :style="{ height: `${rowHeight}px`, gridTemplateColumns: gridTemplate }"
            :aria-selected="entry.selected ? 'true' : 'false'"
            @click="selectIndex(entry.index)"
            @dblclick="activateIndex(entry.index)"
          >
            <div
              v-for="col in columns"
              :key="col.key"
              role="cell"
              class="zgy-table__cell"
              :class="`zgy-table__align--${col.align || 'left'}`"
            >
              <slot
                :name="`cell-${col.key}`"
                :row="entry.row"
                :column="col"
                :value="entry.row[col.key]"
                :index="entry.index"
              >
                <slot name="cell" :row="entry.row" :column="col" :value="entry.row[col.key]">
                  {{ entry.row[col.key] }}
                </slot>
              </slot>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Performance rule: zero per-row backdrop-filter inside ZTable. */
.zgy-table {
  display: flex;
  flex-direction: column;
  width: 100%;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  overflow: hidden;
}

.zgy-table__header {
  display: grid;
  background: var(--zgy-surface);
  border-bottom: 1px solid var(--zgy-soft-border);
}

.zgy-table__th {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  padding: 6px var(--zgy-sp-md);
  border: 0;
  border-right: 1px solid var(--zgy-hairline);
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  text-align: left;
  cursor: default;
}

.zgy-table__th:last-child {
  border-right: 0;
}

.zgy-table__th--sortable {
  cursor: pointer;
}

.zgy-table__th--sortable:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-table__th-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-table__sort-icon {
  color: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-table__align--center {
  justify-content: center;
  text-align: center;
}

.zgy-table__align--right {
  justify-content: flex-end;
  text-align: right;
}

.zgy-table__viewport {
  position: relative;
  overflow-y: auto;
  overflow-x: auto;
  outline: none;
}

.zgy-table__viewport:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--zgy-accent);
}

.zgy-table__empty {
  padding: var(--zgy-sp-lg);
}

.zgy-table__spacer {
  position: relative;
  width: 100%;
}

.zgy-table__window {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.zgy-table__row {
  display: grid;
  align-items: center;
  border-bottom: 1px solid var(--zgy-hairline);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-small);
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  user-select: none;
  contain: layout style;
}

.zgy-table__row--striped {
  background: var(--zgy-table-stripe);
}

.zgy-table__row:hover {
  background: var(--zgy-control-bg);
}

.zgy-table__row--selected,
.zgy-table__row--selected:hover {
  background: var(--zgy-selected);
}

.zgy-table__cell {
  display: flex;
  align-items: center;
  min-width: 0;
  padding: 0 var(--zgy-sp-md);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
