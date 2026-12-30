<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "../components/ZIcon.vue";

export interface ZCommandSearchItem {
  id: string;
  label: string;
  category?: string;
  description?: string;
  shortcut?: string;
  icon?: ZgyIconName;
  disabled?: boolean;
}

export interface ZCommandSearchProps {
  items: ZCommandSearchItem[];
  placeholder?: string;
  emptyText?: string;
  maxHeight?: number;
}

const props = withDefaults(defineProps<ZCommandSearchProps>(), {
  placeholder: "Search nodes or commands…",
  emptyText: "No matching items",
  maxHeight: 280,
});

const emit = defineEmits<{
  select: [item: ZCommandSearchItem];
  escape: [];
}>();

const query = ref("");
const activeIndex = ref(0);
const inputRef = ref<HTMLInputElement | null>(null);
const listRef = ref<HTMLElement | null>(null);

/** Lightweight fuzzy subsequence matcher with score + matched character indices. */
function fuzzyMatch(text: string, pattern: string): { score: number; indices: number[] } | null {
  const t = text.toLowerCase();
  const p = pattern.toLowerCase();
  const sub = t.indexOf(p);
  if (sub !== -1) {
    const indices = Array.from({ length: p.length }, (_, k) => sub + k);
    return { score: (sub === 0 ? 120 : 80) - sub, indices };
  }
  const indices: number[] = [];
  let ti = 0;
  let pi = 0;
  let streak = 0;
  let score = 0;
  while (ti < t.length && pi < p.length) {
    if (t[ti] === p[pi]) {
      indices.push(ti);
      streak += 1;
      score += 10 + streak * 4 + (ti === 0 || t[ti - 1] === " " ? 6 : 0);
      pi += 1;
    } else {
      streak = 0;
    }
    ti += 1;
  }
  return pi === p.length ? { score, indices } : null;
}

interface RankedEntry {
  item: ZCommandSearchItem;
  score: number;
  labelIndices: number[];
}

const ranked = computed<RankedEntry[]>(() => {
  const q = query.value.trim();
  if (!q) {
    return props.items.map((item) => ({ item, score: 0, labelIndices: [] }));
  }
  const out: RankedEntry[] = [];
  for (const item of props.items) {
    const labelHit = fuzzyMatch(item.label, q);
    const catHit = item.category ? fuzzyMatch(item.category, q) : null;
    const descHit = item.description ? fuzzyMatch(item.description, q) : null;
    if (!labelHit && !catHit && !descHit) continue;
    const score = Math.max(
      labelHit ? labelHit.score + 20 : -1,
      catHit ? catHit.score : -1,
      descHit ? descHit.score - 10 : -1,
    );
    out.push({ item, score, labelIndices: labelHit?.indices ?? [] });
  }
  return out.sort((a, b) => b.score - a.score);
});

const grouped = computed(() => {
  const buckets = new Map<string | null, RankedEntry[]>();
  for (const entry of ranked.value) {
    const cat = entry.item.category ?? null;
    const list = buckets.get(cat);
    if (list) list.push(entry);
    else buckets.set(cat, [entry]);
  }
  const sections: Array<{ category: string | null; entries: Array<{ entry: RankedEntry; flatIdx: number }> }> = [];
  let flatIdx = 0;
  for (const [category, entries] of buckets.entries()) {
    sections.push({
      category,
      entries: entries.map((entry) => ({ entry, flatIdx: flatIdx++ })),
    });
  }
  return sections;
});

const flatItems = computed(() =>
  grouped.value.flatMap((section) => section.entries.map((x) => x.entry.item)),
);

watch(
  flatItems,
  (list) => {
    activeIndex.value = list.findIndex((item) => !item.disabled);
  },
  { immediate: true },
);

/** Safe character-index highlight splitting (zero v-html). */
const highlightByIndices = (text: string, indices: number[]) => {
  if (!indices.length) return [{ text, match: false }];
  const set = new Set(indices);
  const parts: Array<{ text: string; match: boolean }> = [];
  let cur = "";
  let curMatch = set.has(0);
  for (let i = 0; i < text.length; i += 1) {
    const isMatch = set.has(i);
    if (isMatch !== curMatch) {
      if (cur) parts.push({ text: cur, match: curMatch });
      cur = text[i];
      curMatch = isMatch;
    } else {
      cur += text[i];
    }
  }
  if (cur) parts.push({ text: cur, match: curMatch });
  return parts;
};

const scrollActive = () => {
  nextTick(() => {
    const el = listRef.value?.querySelector(`[data-cmd-idx="${activeIndex.value}"]`) as HTMLElement | null;
    el?.scrollIntoView?.({ block: "nearest" });
  });
};

const moveActive = (delta: 1 | -1) => {
  const list = flatItems.value;
  if (list.length === 0) return;
  let idx = activeIndex.value;
  for (let i = 0; i < list.length; i += 1) {
    idx = (idx + delta + list.length) % list.length;
    if (!list[idx].disabled) {
      activeIndex.value = idx;
      scrollActive();
      return;
    }
  }
};

const pick = (item: ZCommandSearchItem) => {
  if (item.disabled) return;
  emit("select", item);
};

const onKeyDown = (e: KeyboardEvent) => {
  const list = flatItems.value;
  if (e.key === "ArrowDown") {
    e.preventDefault();
    moveActive(1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    moveActive(-1);
  } else if (e.key === "Home") {
    e.preventDefault();
    activeIndex.value = list.findIndex((x) => !x.disabled);
    scrollActive();
  } else if (e.key === "End") {
    e.preventDefault();
    for (let i = list.length - 1; i >= 0; i -= 1) {
      if (!list[i].disabled) {
        activeIndex.value = i;
        scrollActive();
        break;
      }
    }
  } else if (e.key === "Enter") {
    e.preventDefault();
    const target = list[activeIndex.value] ?? list.find((x) => !x.disabled);
    if (target) pick(target);
  } else if (e.key === "Escape") {
    e.preventDefault();
    if (query.value) query.value = "";
    else emit("escape");
  }
};

const focus = () => inputRef.value?.focus();
defineExpose({ focus, query });
</script>

<template>
  <div class="zgy-cmd zgy-overlay-surface" @keydown="onKeyDown">
    <div class="zgy-cmd__header">
      <ZIcon name="search" :size="14" class="zgy-cmd__icon" />
      <input
        ref="inputRef"
        v-model="query"
        class="zgy-cmd__input"
        type="text"
        role="combobox"
        aria-expanded="true"
        :placeholder="placeholder"
      />
      <button
        v-if="query"
        type="button"
        class="zgy-cmd__clear"
        aria-label="Clear query"
        @click="query = ''"
      >
        <ZIcon name="close" :size="12" />
      </button>
    </div>
    <div ref="listRef" class="zgy-cmd__list" role="listbox" :style="{ maxHeight: `${maxHeight}px` }">
      <template v-for="(section, sIdx) in grouped" :key="section.category ?? `c-${sIdx}`">
        <div v-if="section.category" class="zgy-cmd__section">{{ section.category }}</div>
        <button
          v-for="row in section.entries"
          :key="row.entry.item.id"
          :data-cmd-idx="row.flatIdx"
          type="button"
          role="option"
          tabindex="-1"
          class="zgy-cmd__item"
          :class="{
            'zgy-cmd__item--active': row.flatIdx === activeIndex,
            'zgy-cmd__item--disabled': row.entry.item.disabled,
          }"
          :aria-selected="row.flatIdx === activeIndex ? 'true' : 'false'"
          :disabled="row.entry.item.disabled"
          @pointerenter="activeIndex = row.flatIdx"
          @click="pick(row.entry.item)"
        >
          <ZIcon :name="row.entry.item.icon || 'node'" :size="14" class="zgy-cmd__item-icon" />
          <div class="zgy-cmd__meta">
            <div class="zgy-cmd__label">
              <template v-for="(part, pIdx) in highlightByIndices(row.entry.item.label, row.entry.labelIndices)" :key="pIdx">
                <mark v-if="part.match" class="zgy-cmd__mark">{{ part.text }}</mark>
                <span v-else>{{ part.text }}</span>
              </template>
            </div>
            <div v-if="row.entry.item.description" class="zgy-cmd__desc">{{ row.entry.item.description }}</div>
          </div>
          <kbd v-if="row.entry.item.shortcut" class="zgy-cmd__kbd">{{ row.entry.item.shortcut }}</kbd>
        </button>
      </template>
      <div v-if="ranked.length === 0" class="zgy-cmd__empty">{{ emptyText }}</div>
    </div>
  </div>
</template>

<style scoped>
.zgy-cmd {
  display: flex;
  flex-direction: column;
  width: 100%;
  border-radius: var(--zgy-r-panel);
  overflow: hidden;
}

.zgy-cmd__header {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  padding: 10px 12px;
  border-bottom: 1px solid var(--zgy-hairline);
}

.zgy-cmd__icon {
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-cmd__input {
  flex: 1 1 auto;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
}

.zgy-cmd__clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-cmd__list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: var(--zgy-sp-xs);
  overflow-y: auto;
}

.zgy-cmd__section {
  padding: 5px 10px 2px;
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--zgy-subtle);
}

.zgy-cmd__item {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  width: 100%;
  padding: 7px 10px;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  text-align: left;
  cursor: pointer;
}

.zgy-cmd__item--active:not(:disabled) {
  background: var(--zgy-selected);
}

.zgy-cmd__item--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-cmd__item-icon {
  color: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-cmd__meta {
  flex: 1 1 auto;
  min-width: 0;
}

.zgy-cmd__label {
  font-size: var(--zgy-fs-body);
  font-weight: 500;
}

.zgy-cmd__mark {
  background: color-mix(in srgb, var(--zgy-accent) 34%, transparent);
  color: var(--zgy-text);
  border-radius: 2px;
  padding: 0 1px;
}

.zgy-cmd__desc {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-cmd__kbd {
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-cmd__empty {
  padding: var(--zgy-sp-xxl);
  text-align: center;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-subtle);
}
</style>
