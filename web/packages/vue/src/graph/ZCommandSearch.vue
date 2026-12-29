<script setup lang="ts">
import { computed, ref, watch } from "vue";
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

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase();
  if (!q) return props.items;
  return props.items.filter(
    (item) =>
      item.label.toLowerCase().includes(q) ||
      (item.category && item.category.toLowerCase().includes(q)) ||
      (item.description && item.description.toLowerCase().includes(q)),
  );
});

watch(filtered, (list) => {
  activeIndex.value = list.findIndex((i) => !i.disabled);
});

/** Safe substring splitting (never uses v-html on user input). */
const highlightParts = (text: string) => {
  const q = query.value.trim();
  if (!q) return [{ text, match: false }];
  const lower = text.toLowerCase();
  const qLower = q.toLowerCase();
  const parts: Array<{ text: string; match: boolean }> = [];
  let cursor = 0;
  let found = lower.indexOf(qLower, cursor);
  while (found !== -1) {
    if (found > cursor) {
      parts.push({ text: text.slice(cursor, found), match: false });
    }
    parts.push({ text: text.slice(found, found + q.length), match: true });
    cursor = found + q.length;
    found = lower.indexOf(qLower, cursor);
  }
  if (cursor < text.length) {
    parts.push({ text: text.slice(cursor), match: false });
  }
  return parts;
};

const moveActive = (delta: 1 | -1) => {
  const list = filtered.value;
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

const pick = (item: ZCommandSearchItem) => {
  if (item.disabled) return;
  emit("select", item);
};

const onKeyDown = (e: KeyboardEvent) => {
  if (e.key === "ArrowDown") {
    e.preventDefault();
    moveActive(1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    moveActive(-1);
  } else if (e.key === "Home") {
    e.preventDefault();
    activeIndex.value = filtered.value.findIndex((i) => !i.disabled);
  } else if (e.key === "End") {
    e.preventDefault();
    for (let i = filtered.value.length - 1; i >= 0; i -= 1) {
      if (!filtered.value[i].disabled) {
        activeIndex.value = i;
        break;
      }
    }
  } else if (e.key === "Enter") {
    e.preventDefault();
    const target = filtered.value[activeIndex.value];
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
  <div class="zgy-cmd zgy-overlay-surface">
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
        @keydown="onKeyDown"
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
    <div class="zgy-cmd__list" role="listbox" :style="{ maxHeight: `${maxHeight}px` }">
      <button
        v-for="(item, idx) in filtered"
        :key="item.id"
        type="button"
        role="option"
        class="zgy-cmd__item"
        :class="{
          'zgy-cmd__item--active': idx === activeIndex,
          'zgy-cmd__item--disabled': item.disabled,
        }"
        :aria-selected="idx === activeIndex ? 'true' : 'false'"
        :disabled="item.disabled"
        @pointerenter="activeIndex = idx"
        @click="pick(item)"
      >
        <ZIcon :name="item.icon || 'node'" :size="14" class="zgy-cmd__item-icon" />
        <div class="zgy-cmd__meta">
          <div class="zgy-cmd__label">
            <template v-for="(part, pIdx) in highlightParts(item.label)" :key="pIdx">
              <mark v-if="part.match" class="zgy-cmd__mark">{{ part.text }}</mark>
              <span v-else>{{ part.text }}</span>
            </template>
          </div>
          <div v-if="item.description" class="zgy-cmd__desc">{{ item.description }}</div>
        </div>
        <span v-if="item.category" class="zgy-cmd__cat">{{ item.category }}</span>
        <kbd v-if="item.shortcut" class="zgy-cmd__kbd">{{ item.shortcut }}</kbd>
      </button>
      <div v-if="filtered.length === 0" class="zgy-cmd__empty">{{ emptyText }}</div>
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
  background: rgba(77, 120, 168, 0.34);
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

.zgy-cmd__cat {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: var(--zgy-r-xs);
  background: var(--zgy-control-bg);
  color: var(--zgy-subtle);
  flex-shrink: 0;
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
