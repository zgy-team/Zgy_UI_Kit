<script setup lang="ts" generic="T extends Record<string, any>">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import ZCheckbox from "./ZCheckbox.vue";
import ZEmptyState from "./ZEmptyState.vue";
import ZIcon from "./ZIcon.vue";
import ZPopover from "./ZPopover.vue";

export interface ZTableColumn {
  key: string;
  label: string;
  width?: string;
  minWidth?: number;
  align?: "left" | "center" | "right";
  sortable?: boolean;
  resizable?: boolean;
  hideable?: boolean;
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
  resizableColumns?: boolean;
  columnToggle?: boolean;
  hiddenColumns?: string[];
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
  resizableColumns: false,
  columnToggle: false,
  hiddenColumns: undefined,
  emptyTitle: "No rows",
  emptyDescription: undefined,
  ariaLabel: "Data table",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string | number];
  "update:hiddenColumns": [keys: string[]];
  "column-resize": [payload: { key: string; width: number }];
  select: [row: T, index: number];
  activate: [row: T, index: number];
  sort: [payload: { key: string | null; direction: "asc" | "desc" | "none" }];
}>();

const viewportRef = ref<HTMLElement | null>(null);
const headerRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);
const measuredHeight = ref<number>(typeof props.height === "number" ? props.height : 300);
const headerHeight = ref<number>(32);
const sortKey = ref<string | null>(null);
const sortDir = ref<"asc" | "desc" | "none">("none");
const internalHidden = ref<string[]>([]);
const columnWidths = ref<Record<string, number>>({});
let resizingState: { key: string; pid: number; startX: number; startW: number; minW: number } | null = null;
let ro: ResizeObserver | null = null;
let scrollRaf = 0;
let pendingScrollTop = 0;

onMounted(() => {
  if (headerRef.value && headerRef.value.offsetHeight > 0) {
    headerHeight.value = headerRef.value.offsetHeight;
  }
  if (typeof ResizeObserver !== "undefined" && viewportRef.value) {
    if (viewportRef.value.clientHeight > 0) {
      measuredHeight.value = viewportRef.value.clientHeight;
    }
    ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.target === viewportRef.value && entry.contentRect.height > 0) {
          measuredHeight.value = entry.contentRect.height;
        } else if (entry.target === headerRef.value && entry.contentRect.height > 0) {
          headerHeight.value = entry.contentRect.height;
        }
      }
    });
    ro.observe(viewportRef.value);
    if (headerRef.value) ro.observe(headerRef.value);
  }
});

onBeforeUnmount(() => {
  resizingState = null;
  ro?.disconnect();
  ro = null;
  if (scrollRaf) {
    cancelAnimationFrame(scrollRaf);
    scrollRaf = 0;
  }
});

const activeHidden = computed(() => props.hiddenColumns ?? internalHidden.value);

const visibleColumns = computed(() => {
  const list = props.columns.filter((c) => !activeHidden.value.includes(c.key));
  return list.length > 0 ? list : props.columns.slice(0, 1);
});

const isColumnHidden = (key: string) => activeHidden.value.includes(key);

const canHideColumn = (col: ZTableColumn) => {
  if (col.hideable === false) return false;
  if (isColumnHidden(col.key)) return true;
  return visibleColumns.value.length > 1;
};

const setColumnVisible = (col: ZTableColumn, visible: boolean) => {
  if (!visible && !canHideColumn(col)) return;
  if (!visible && resizingState?.key === col.key) resizingState = null;
  const set = new Set(activeHidden.value);
  if (visible) set.delete(col.key);
  else set.add(col.key);
  const next = [...set];
  if (props.hiddenColumns === undefined) internalHidden.value = next;
  emit("update:hiddenColumns", next);
};

const parseMinColumnWidth = (width?: string): number => {
  if (!width) return 120;
  const minmax = width.match(/minmax\(\s*([\d.]+)px/i);
  if (minmax) return Number(minmax[1]);
  const px = width.match(/^([\d.]+)px$/i);
  if (px) return Number(px[1]);
  return 120;
};

const gridTemplate = computed(() =>
  visibleColumns.value
    .map((c) => {
      const override = columnWidths.value[c.key];
      if (override !== undefined) return `${override}px`;
      return c.width || "minmax(120px, 1fr)";
    })
    .join(" "),
);

const minTableWidth = computed(() =>
  visibleColumns.value.reduce((sum, col) => {
    const override = columnWidths.value[col.key];
    return sum + (override !== undefined ? override : parseMinColumnWidth(col.width));
  }, 0),
);

const isColumnResizable = (col: ZTableColumn) => col.resizable ?? props.resizableColumns;

const onResizePointerDown = (col: ZTableColumn, e: PointerEvent) => {
  if (!isColumnResizable(col)) return;
  e.preventDefault();
  e.stopPropagation();
  const handle = e.currentTarget as HTMLElement;
  const headerCell = handle.closest(".zgy-table__th-wrap") as HTMLElement | null;
  const fallbackW = columnWidths.value[col.key] ?? parseMinColumnWidth(col.width);
  const rectW = headerCell?.getBoundingClientRect().width ?? 0;
  const startW = rectW > 0 ? rectW : fallbackW;
  resizingState = {
    key: col.key,
    pid: e.pointerId,
    startX: e.clientX,
    startW,
    minW: col.minWidth ?? 64,
  };
  handle.setPointerCapture?.(e.pointerId);
};

const onResizePointerMove = (e: PointerEvent) => {
  if (!resizingState || resizingState.pid !== e.pointerId) return;
  if (e.pointerType === "mouse" && e.buttons === 0) {
    onResizePointerUp(e);
    return;
  }
  e.stopPropagation();
  const nextW = Math.max(resizingState.minW, Math.round(resizingState.startW + (e.clientX - resizingState.startX)));
  columnWidths.value = { ...columnWidths.value, [resizingState.key]: nextW };
  emit("column-resize", { key: resizingState.key, width: nextW });
};

const onResizePointerUp = (e: PointerEvent) => {
  if (!resizingState || resizingState.pid !== e.pointerId) return;
  const el = e.currentTarget as HTMLElement | null;
  if (el?.hasPointerCapture?.(e.pointerId)) {
    el.releasePointerCapture(e.pointerId);
  }
  e.stopPropagation();
  resizingState = null;
};

const innerStyle = computed(() => ({
  minWidth: `${minTableWidth.value}px`,
}));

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

const bodyHeight = computed(() => Math.max(props.rowHeight, measuredHeight.value - headerHeight.value));

const windowRange = computed(() => {
  const count = sortedRows.value.length;
  if (count === 0) return { start: 0, end: 0 };
  const maxScroll = Math.max(0, totalHeight.value - bodyHeight.value);
  const effectiveScroll = Math.max(0, Math.min(scrollTop.value, maxScroll));
  const visible = Math.ceil(bodyHeight.value / props.rowHeight);
  const start = Math.max(0, Math.floor(effectiveScroll / props.rowHeight) - props.overscan);
  const end = Math.min(count, start + visible + props.overscan * 2);
  return { start, end };
});

watch(totalHeight, (nextTotal) => {
  const maxScroll = Math.max(0, nextTotal - bodyHeight.value);
  if (scrollTop.value > maxScroll) {
    scrollTop.value = maxScroll;
    pendingScrollTop = maxScroll;
    if (viewportRef.value) viewportRef.value.scrollTop = maxScroll;
  }
});

watch(
  () => props.height,
  (nextHeight) => {
    if (typeof nextHeight === "number") measuredHeight.value = nextHeight;
  },
);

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
  const target = e.target as HTMLElement | null;
  if (
    target &&
    target !== viewportRef.value &&
    target.closest?.("button, input, select, textarea, a, [contenteditable]")
  ) {
    return;
  }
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
    if (top < el.scrollTop) {
      el.scrollTop = scrollTop.value = pendingScrollTop = top;
    } else if (bottom > el.scrollTop + bodyHeight.value) {
      el.scrollTop = scrollTop.value = pendingScrollTop = bottom - bodyHeight.value;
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
    <div v-if="columnToggle" class="zgy-table__toolbar">
      <span class="zgy-table__toolbar-meta">{{ visibleColumns.length }} / {{ columns.length }} columns</span>
      <ZPopover title="Columns" placement="bottom" :width="210">
        <button type="button" class="zgy-table__col-btn" aria-label="Toggle columns">
          <ZIcon name="sliders" :size="12" />
          <span>Columns</span>
        </button>
        <template #content>
          <div class="zgy-table__col-menu">
            <ZCheckbox
              v-for="col in columns"
              :key="col.key"
              :model-value="!isColumnHidden(col.key)"
              :label="col.label"
              :disabled="!isColumnHidden(col.key) && !canHideColumn(col)"
              @update:model-value="(val) => setColumnVisible(col, val)"
            />
          </div>
        </template>
      </ZPopover>
    </div>
    <div
      ref="viewportRef"
      class="zgy-table__viewport"
      tabindex="0"
      :style="viewportStyle"
      @scroll.passive="onScroll"
      @keydown="onKeyDown"
    >
      <div class="zgy-table__inner" :style="innerStyle">
        <div
          ref="headerRef"
          class="zgy-table__header"
          role="row"
          :style="{ gridTemplateColumns: gridTemplate }"
        >
          <div
            v-for="col in visibleColumns"
            :key="col.key"
            class="zgy-table__th-wrap"
            role="presentation"
          >
            <button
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
            <span
              v-if="isColumnResizable(col)"
              class="zgy-table__resizer"
              :aria-label="`Resize ${col.label} column`"
              role="separator"
              aria-orientation="vertical"
              @pointerdown="onResizePointerDown(col, $event)"
              @pointermove="onResizePointerMove"
              @pointerup="onResizePointerUp"
              @pointercancel="onResizePointerUp"
              @lostpointercapture="onResizePointerUp"
              @click.stop
            />
          </div>
        </div>

        <div class="zgy-table__body" role="rowgroup">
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
                  v-for="col in visibleColumns"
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

.zgy-table__inner {
  width: 100%;
}

.zgy-table__header {
  position: sticky;
  top: 0;
  z-index: 2;
  display: grid;
  width: 100%;
  background: var(--zgy-surface);
  border-bottom: 1px solid var(--zgy-soft-border);
}

.zgy-table__body {
  width: 100%;
}

.zgy-table__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-sm);
  padding: 5px var(--zgy-sp-md);
  border-bottom: 1px solid var(--zgy-hairline);
  background: var(--zgy-surface);
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
}

.zgy-table__toolbar-meta {
  font-variant-numeric: tabular-nums;
}

.zgy-table__col-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 24px;
  padding: 0 8px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-caption);
  cursor: pointer;
}

.zgy-table__col-btn:hover {
  background: var(--zgy-control-hover);
}

.zgy-table__col-menu {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.zgy-table__th-wrap {
  position: relative;
  display: flex;
  min-width: 0;
  border-right: 1px solid var(--zgy-hairline);
}

.zgy-table__th-wrap:last-child {
  border-right: 0;
}

.zgy-table__th {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: 1 1 auto;
  width: 100%;
  min-width: 0;
  padding: 6px var(--zgy-sp-md);
  border: 0;
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  text-align: left;
  cursor: default;
}

.zgy-table__th--sortable {
  cursor: pointer;
}

.zgy-table__th--sortable:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-table__resizer {
  position: absolute;
  top: 0;
  right: -3px;
  bottom: 0;
  width: 6px;
  cursor: col-resize;
  z-index: 3;
  touch-action: none;
}

.zgy-table__resizer:hover,
.zgy-table__resizer:active {
  background: var(--zgy-accent);
  opacity: 0.45;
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
