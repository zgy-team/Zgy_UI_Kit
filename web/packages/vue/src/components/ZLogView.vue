<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import ZButton from "./ZButton.vue";
import ZIcon from "./ZIcon.vue";
import ZSearchField from "./ZSearchField.vue";

export type ZLogLevel = "debug" | "info" | "warn" | "error";

export interface ZLogEntry {
  id: string | number;
  timestamp: string;
  level: ZLogLevel;
  source?: string;
  message: string;
}

export interface ZLogViewProps {
  entries: ZLogEntry[];
  height?: number;
  rowHeight?: number;
  autoScroll?: boolean;
  showToolbar?: boolean;
}

const props = withDefaults(defineProps<ZLogViewProps>(), {
  height: 300,
  rowHeight: 24,
  autoScroll: true,
  showToolbar: true,
});

const emit = defineEmits<{
  clear: [];
}>();

const LEVELS: ZLogLevel[] = ["debug", "info", "warn", "error"];
const enabledLevels = ref<Set<ZLogLevel>>(new Set(["info", "warn", "error"]));
const query = ref("");
const viewportRef = ref<HTMLElement | null>(null);
const scrollTop = ref(0);
const measuredHeight = ref(props.height);
const pinnedBottom = ref(props.autoScroll);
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
  if (props.autoScroll && filtered.value.length > 0) {
    const target = Math.max(0, totalHeight.value - measuredHeight.value);
    pendingScrollTop = target;
    scrollTop.value = target;
    if (viewportRef.value) viewportRef.value.scrollTop = target;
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

const levelCounts = computed(() => {
  const counts: Record<ZLogLevel, number> = { debug: 0, info: 0, warn: 0, error: 0 };
  for (const entry of props.entries) {
    counts[entry.level] += 1;
  }
  return counts;
});

const toggleLevel = (lvl: ZLogLevel) => {
  const next = new Set(enabledLevels.value);
  if (next.has(lvl)) next.delete(lvl);
  else next.add(lvl);
  enabledLevels.value = next;
  scrollTop.value = 0;
  pendingScrollTop = 0;
  pinnedBottom.value = false;
  if (viewportRef.value) viewportRef.value.scrollTop = 0;
};

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase();
  const active = enabledLevels.value;
  return props.entries.filter((entry) => {
    if (!active.has(entry.level)) return false;
    if (!q) return true;
    return (
      entry.message.toLowerCase().includes(q) ||
      (entry.source && entry.source.toLowerCase().includes(q))
    );
  });
});

/** Safe substring highlight splitting (zero v-html). */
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

const totalHeight = computed(() => filtered.value.length * props.rowHeight);

const range = computed(() => {
  const count = filtered.value.length;
  if (count === 0) return { start: 0, end: 0 };
  const maxScroll = Math.max(0, totalHeight.value - measuredHeight.value);
  const effectiveScroll = Math.max(0, Math.min(scrollTop.value, maxScroll));
  const visible = Math.ceil(measuredHeight.value / props.rowHeight);
  const start = Math.max(0, Math.floor(effectiveScroll / props.rowHeight) - 8);
  const end = Math.min(count, start + visible + 16);
  return { start, end };
});

watch(totalHeight, (nextTotal) => {
  const maxScroll = Math.max(0, nextTotal - measuredHeight.value);
  if (scrollTop.value > maxScroll) {
    scrollTop.value = maxScroll;
    pendingScrollTop = maxScroll;
    if (viewportRef.value) viewportRef.value.scrollTop = maxScroll;
  }
});

const visibleRows = computed(() => filtered.value.slice(range.value.start, range.value.end));
const offsetY = computed(() => range.value.start * props.rowHeight);

const hasQuery = computed(() => query.value.trim().length > 0);
let scrollRaf = 0;
let pendingScrollTop = 0;
let pendingPinned = props.autoScroll;

const onScroll = (e: Event) => {
  const el = e.target as HTMLElement;
  pendingScrollTop = el.scrollTop;
  const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
  pendingPinned = distFromBottom <= props.rowHeight * 1.5;
  if (!scrollRaf) {
    scrollTop.value = pendingScrollTop;
    pinnedBottom.value = pendingPinned;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      if (scrollTop.value !== pendingScrollTop) scrollTop.value = pendingScrollTop;
      if (pinnedBottom.value !== pendingPinned) pinnedBottom.value = pendingPinned;
    });
  }
};

const jumpToLatest = () => {
  const el = viewportRef.value;
  pinnedBottom.value = true;
  pendingPinned = true;
  if (!el) return;
  const target = Math.max(0, totalHeight.value - measuredHeight.value);
  el.scrollTop = target;
  pendingScrollTop = target;
  scrollTop.value = target;
};

watch(
  () => filtered.value.length,
  () => {
    if (props.autoScroll && pinnedBottom.value) {
      nextTick(() => {
        const el = viewportRef.value;
        if (!el) return;
        el.scrollTop = Math.max(0, totalHeight.value - measuredHeight.value);
        scrollTop.value = el.scrollTop;
      });
    }
  },
);

const copyAll = () => {
  const text = filtered.value
    .map((e) => `${e.timestamp} [${e.level.toUpperCase()}]${e.source ? ` ${e.source}:` : ""} ${e.message}`)
    .join("\n");
  navigator?.clipboard?.writeText?.(text).catch(() => {});
};
</script>

<template>
  <div class="zgy-log">
    <div v-if="showToolbar" class="zgy-log__toolbar">
      <div class="zgy-log__levels">
        <button
          v-for="lvl in LEVELS"
          :key="lvl"
          type="button"
          class="zgy-log__chip"
          :class="[`zgy-log__chip--${lvl}`, { 'zgy-log__chip--active': enabledLevels.has(lvl) }]"
          :aria-pressed="enabledLevels.has(lvl) ? 'true' : 'false'"
          @click="toggleLevel(lvl)"
        >
          <span>{{ lvl.toUpperCase() }}</span>
          <span class="zgy-log__count">{{ levelCounts[lvl] }}</span>
        </button>
      </div>
      <div class="zgy-log__search">
        <ZSearchField v-model="query" placeholder="Filter logs…" aria-label="Filter logs" />
      </div>
      <div class="zgy-log__actions">
        <ZButton size="sm" variant="ghost" icon="copy" aria-label="Copy logs" @click="copyAll" />
        <ZButton size="sm" variant="ghost" icon="trash" aria-label="Clear logs" @click="emit('clear')" />
      </div>
    </div>
    <div class="zgy-log__stage">
      <div
        ref="viewportRef"
        class="zgy-log__viewport"
        role="log"
        aria-live="polite"
        :style="{ height: `${height}px` }"
        @scroll.passive="onScroll"
      >
        <div class="zgy-log__spacer" :style="{ height: `${totalHeight}px` }">
          <div class="zgy-log__window" :style="{ transform: `translate3d(0, ${offsetY}px, 0)` }">
            <div
              v-for="entry in visibleRows"
              :key="entry.id"
              class="zgy-log__row"
              :class="`zgy-log__row--${entry.level}`"
              :style="{ height: `${rowHeight}px` }"
            >
              <span class="zgy-log__time">{{ entry.timestamp }}</span>
              <span class="zgy-log__level">{{ entry.level.toUpperCase() }}</span>
              <span v-if="entry.source" class="zgy-log__source">
                <template v-if="hasQuery">
                  <template v-for="(part, pIdx) in highlightParts(entry.source)" :key="pIdx">
                    <mark v-if="part.match" class="zgy-log__mark">{{ part.text }}</mark>
                    <span v-else>{{ part.text }}</span>
                  </template>
                </template>
                <template v-else>{{ entry.source }}</template>
              </span>
              <span class="zgy-log__msg" :title="entry.message">
                <template v-if="hasQuery">
                  <template v-for="(part, pIdx) in highlightParts(entry.message)" :key="pIdx">
                    <mark v-if="part.match" class="zgy-log__mark">{{ part.text }}</mark>
                    <span v-else>{{ part.text }}</span>
                  </template>
                </template>
                <template v-else>{{ entry.message }}</template>
              </span>
            </div>
          </div>
        </div>
        <div v-if="filtered.length === 0" class="zgy-log__empty">No matching log entries</div>
      </div>
      <Transition name="zgy-fade">
        <button
          v-if="!pinnedBottom && filtered.length > 0"
          type="button"
          class="zgy-log__jump"
          @click="jumpToLatest"
        >
          <ZIcon name="chevron-down" :size="12" />
          <span>Jump to latest</span>
        </button>
      </Transition>
    </div>
    <div class="zgy-log__footer">
      <span>{{ filtered.length.toLocaleString() }} / {{ entries.length.toLocaleString() }} entries</span>
      <span v-if="!pinnedBottom">Scroll paused</span>
    </div>
  </div>
</template>

<style scoped>
.zgy-log {
  display: flex;
  flex-direction: column;
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  overflow: hidden;
}

.zgy-log__toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--zgy-sp-sm);
  padding: var(--zgy-sp-sm) var(--zgy-sp-md);
  background: var(--zgy-surface);
  border-bottom: 1px solid var(--zgy-soft-border);
}

.zgy-log__levels {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
}

.zgy-log__chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 7px;
  border-radius: var(--zgy-r-xs);
  border: 1px solid var(--zgy-soft-border);
  background: transparent;
  color: var(--zgy-subtle);
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
}

.zgy-log__count {
  opacity: 0.72;
  font-weight: 400;
}

.zgy-log__chip--active {
  color: var(--zgy-text);
  background: var(--zgy-control-bg);
  border-color: var(--zgy-border);
}

.zgy-log__chip--warn.zgy-log__chip--active {
  color: var(--zgy-warn);
  border-color: var(--zgy-warn-border);
  background: var(--zgy-warn-bg);
}

.zgy-log__chip--error.zgy-log__chip--active {
  color: var(--zgy-danger);
  border-color: var(--zgy-danger-border);
  background: var(--zgy-danger-bg);
}

.zgy-log__search {
  flex: 1 1 140px;
  min-width: 120px;
}

.zgy-log__actions {
  display: flex;
  align-items: center;
  gap: 2px;
}

.zgy-log__stage {
  position: relative;
}

.zgy-log__viewport {
  position: relative;
  overflow-y: auto;
  overflow-x: hidden;
  font-family: var(--zgy-font-mono);
  font-size: var(--zgy-fs-small);
}

.zgy-log__spacer {
  position: relative;
  width: 100%;
}

.zgy-log__window {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.zgy-log__row {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  padding: 0 var(--zgy-sp-md);
  white-space: nowrap;
  border-bottom: 1px solid var(--zgy-hairline);
  contain: layout style;
}

.zgy-log__row--warn {
  background: rgba(201, 165, 99, 0.05);
}

.zgy-log__row--error {
  background: rgba(196, 116, 124, 0.08);
}

.zgy-log__time {
  color: var(--zgy-subtle);
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

.zgy-log__level {
  min-width: 40px;
  font-size: 10px;
  font-weight: 700;
  color: var(--zgy-muted);
  flex-shrink: 0;
}

.zgy-log__row--info .zgy-log__level {
  color: var(--zgy-accent);
}

.zgy-log__row--warn .zgy-log__level {
  color: var(--zgy-warn);
}

.zgy-log__row--error .zgy-log__level {
  color: var(--zgy-danger);
}

.zgy-log__source {
  color: var(--zgy-muted);
  flex-shrink: 0;
}

.zgy-log__msg {
  color: var(--zgy-text);
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-log__mark {
  background: rgba(77, 120, 168, 0.36);
  color: var(--zgy-text);
  border-radius: 2px;
  padding: 0 1px;
}

.zgy-log__jump {
  position: absolute;
  right: 14px;
  bottom: 10px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: var(--zgy-r-pill);
  border: 1px solid var(--zgy-border);
  background: var(--zgy-panel);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-caption);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.36);
  cursor: pointer;
}

.zgy-log__jump:hover {
  background: var(--zgy-selected);
  border-color: var(--zgy-accent);
}

.zgy-log__empty {
  padding: var(--zgy-sp-xxl);
  text-align: center;
  color: var(--zgy-subtle);
}

.zgy-log__footer {
  display: flex;
  justify-content: space-between;
  padding: 4px var(--zgy-sp-md);
  background: var(--zgy-surface);
  border-top: 1px solid var(--zgy-hairline);
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  color: var(--zgy-subtle);
}
</style>
