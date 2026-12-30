<script setup lang="ts">
import { computed } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZPaginationProps {
  page: number;
  pageSize?: number;
  total: number;
  disabled?: boolean;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZPaginationProps>(), {
  pageSize: 20,
  disabled: false,
  ariaLabel: "Pagination",
});

const emit = defineEmits<{
  "update:page": [page: number];
  change: [page: number];
}>();

const safeTotal = computed(() => (Number.isFinite(props.total) ? Math.max(0, props.total) : 0));
const safePageSize = computed(() => (Number.isFinite(props.pageSize) ? Math.max(1, props.pageSize) : 20));
const pageCount = computed(() => Math.max(1, Math.ceil(safeTotal.value / safePageSize.value)));
const currentPage = computed(() => {
  const raw = Number.isFinite(props.page) ? Math.round(props.page) : 1;
  return Math.max(1, Math.min(pageCount.value, raw));
});

const rangeText = computed(() => {
  if (safeTotal.value <= 0) return "0 of 0";
  const start = (currentPage.value - 1) * safePageSize.value + 1;
  const end = Math.min(safeTotal.value, currentPage.value * safePageSize.value);
  return `${start}–${end} of ${safeTotal.value}`;
});

const pageItems = computed<Array<number | "ellipsis">>(() => {
  const count = pageCount.value;
  const cur = currentPage.value;
  if (count <= 7) {
    return Array.from({ length: count }, (_, i) => i + 1);
  }
  const items: Array<number | "ellipsis"> = [1];
  const left = Math.max(2, cur - 1);
  const right = Math.min(count - 1, cur + 1);
  if (left > 2) items.push("ellipsis");
  for (let p = left; p <= right; p += 1) items.push(p);
  if (right < count - 1) items.push("ellipsis");
  items.push(count);
  return items;
});

const goTo = (next: number) => {
  if (props.disabled) return;
  const clamped = Math.max(1, Math.min(pageCount.value, next));
  if (clamped === currentPage.value) return;
  emit("update:page", clamped);
  emit("change", clamped);
};
</script>

<template>
  <nav class="zgy-pagination" :aria-label="ariaLabel">
    <span class="zgy-pagination__meta">{{ rangeText }}</span>
    <div class="zgy-pagination__controls">
      <button
        type="button"
        class="zgy-pagination__btn"
        aria-label="Previous page"
        :disabled="disabled || currentPage <= 1"
        @click="goTo(currentPage - 1)"
      >
        <ZIcon name="chevron-left" :size="13" />
      </button>
      <template v-for="(item, idx) in pageItems" :key="`${item}-${idx}`">
        <span v-if="item === 'ellipsis'" class="zgy-pagination__ellipsis" aria-hidden="true">…</span>
        <button
          v-else
          type="button"
          class="zgy-pagination__btn"
          :class="{ 'zgy-pagination__btn--active': item === currentPage }"
          :aria-current="item === currentPage ? 'page' : undefined"
          :disabled="disabled"
          @click="goTo(item)"
        >
          {{ item }}
        </button>
      </template>
      <button
        type="button"
        class="zgy-pagination__btn"
        aria-label="Next page"
        :disabled="disabled || currentPage >= pageCount"
        @click="goTo(currentPage + 1)"
      >
        <ZIcon name="chevron-right" :size="13" />
      </button>
    </div>
  </nav>
</template>

<style scoped>
.zgy-pagination {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
}

.zgy-pagination__meta {
  font-variant-numeric: tabular-nums;
}

.zgy-pagination__controls {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.zgy-pagination__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 26px;
  height: 26px;
  padding: 0 7px;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
  font-family: var(--zgy-font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
}

.zgy-pagination__btn:hover:not(:disabled):not(.zgy-pagination__btn--active) {
  background: var(--zgy-control-hover);
}

.zgy-pagination__btn--active {
  border-color: var(--zgy-accent);
  background: var(--zgy-selected);
  color: var(--zgy-text);
  font-weight: 600;
}

.zgy-pagination__btn:disabled {
  color: var(--zgy-disabled);
  opacity: 0.55;
  cursor: not-allowed;
}

.zgy-pagination__ellipsis {
  padding: 0 4px;
  color: var(--zgy-subtle);
}
</style>
