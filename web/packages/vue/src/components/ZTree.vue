<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "./ZIcon.vue";

export interface ZTreeNode {
  id: string;
  label: string;
  icon?: ZgyIconName;
  badge?: string | number;
  disabled?: boolean;
  children?: ZTreeNode[];
}

export interface ZTreeProps {
  nodes: ZTreeNode[];
  selectedKey?: string | null;
  expandedKeys?: string[];
  filter?: string;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZTreeProps>(), {
  selectedKey: null,
  expandedKeys: undefined,
  filter: "",
  ariaLabel: "Tree view",
});

const emit = defineEmits<{
  "update:selectedKey": [key: string];
  "update:expandedKeys": [keys: string[]];
  select: [node: ZTreeNode];
  toggle: [node: ZTreeNode, expanded: boolean];
}>();

const treeRef = ref<HTMLElement | null>(null);
const localExpanded = ref<Set<string>>(new Set(props.expandedKeys ?? []));
const filterCollapsed = ref<Set<string>>(new Set());

watch(
  () => props.expandedKeys,
  (val) => {
    if (val) localExpanded.value = new Set(val);
  },
);

watch(
  () => props.filter,
  () => {
    filterCollapsed.value = new Set();
  },
);

const isExpanded = (id: string) => localExpanded.value.has(id);

const setExpanded = (node: ZTreeNode, next: boolean) => {
  if (props.filter.trim()) {
    const copy = new Set(filterCollapsed.value);
    if (next) copy.delete(node.id);
    else copy.add(node.id);
    filterCollapsed.value = copy;
    emit("toggle", node, next);
    return;
  }
  const copy = new Set(localExpanded.value);
  if (next) copy.add(node.id);
  else copy.delete(node.id);
  localExpanded.value = copy;
  emit("update:expandedKeys", Array.from(copy));
  emit("toggle", node, next);
};

interface FlatRow {
  node: ZTreeNode;
  depth: number;
  parentId: string | null;
  hasChildren: boolean;
  expanded: boolean;
}

const matchesFilter = (node: ZTreeNode, q: string): boolean => {
  if (!q) return true;
  if (node.label.toLowerCase().includes(q)) return true;
  return Boolean(node.children?.some((c) => matchesFilter(c, q)));
};

const flatRows = computed<FlatRow[]>(() => {
  const q = props.filter.trim().toLowerCase();
  const out: FlatRow[] = [];
  const walk = (list: ZTreeNode[], depth: number, parentId: string | null) => {
    for (const node of list) {
      if (q && !matchesFilter(node, q)) continue;
      const visibleChildren = q
        ? (node.children ?? []).filter((c) => matchesFilter(c, q))
        : (node.children ?? []);
      const hasChildren = visibleChildren.length > 0;
      const expanded = q
        ? hasChildren && !filterCollapsed.value.has(node.id)
        : isExpanded(node.id);
      out.push({ node, depth, parentId, hasChildren, expanded });
      if (hasChildren && expanded) {
        walk(visibleChildren, depth + 1, node.id);
      }
    }
  };
  walk(props.nodes, 0, null);
  return out;
});

const selectNode = (node: ZTreeNode, scroll = false) => {
  if (node.disabled) return;
  emit("update:selectedKey", node.id);
  emit("select", node);
  if (scroll) {
    nextTick(() => {
      const escaped =
        typeof CSS !== "undefined" && typeof CSS.escape === "function"
          ? CSS.escape(node.id)
          : node.id.replace(/["\\]/g, "\\$&");
      const target = treeRef.value?.querySelector(`[data-tree-id="${escaped}"]`) as HTMLElement | null;
      target?.scrollIntoView?.({ block: "nearest" });
    });
  }
};

const onRowClick = (row: FlatRow) => {
  selectNode(row.node);
};

const onChevronClick = (row: FlatRow, e: MouseEvent) => {
  e.stopPropagation();
  if (row.node.disabled || !row.hasChildren) return;
  setExpanded(row.node, !row.expanded);
};

const onKeyDown = (e: KeyboardEvent) => {
  const rows = flatRows.value;
  if (rows.length === 0) return;
  const idx = rows.findIndex((r) => r.node.id === props.selectedKey);
  const current = idx >= 0 ? rows[idx] : null;

  const jumpToEnabled = (startIdx: number, step: 1 | -1) => {
    for (let i = startIdx; i >= 0 && i < rows.length; i += step) {
      if (!rows[i].node.disabled) {
        selectNode(rows[i].node, true);
        return;
      }
    }
  };

  if (e.key === "ArrowDown") {
    e.preventDefault();
    jumpToEnabled(idx < 0 ? 0 : idx + 1, 1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    jumpToEnabled(idx < 0 ? rows.length - 1 : idx - 1, -1);
  } else if (e.key === "Home") {
    e.preventDefault();
    jumpToEnabled(0, 1);
  } else if (e.key === "End") {
    e.preventDefault();
    jumpToEnabled(rows.length - 1, -1);
  } else if (e.key === "ArrowRight" && current) {
    if (current.node.disabled) return;
    e.preventDefault();
    if (current.hasChildren && !current.expanded) {
      setExpanded(current.node, true);
    } else if (current.hasChildren && current.expanded && idx + 1 < rows.length) {
      jumpToEnabled(idx + 1, 1);
    }
  } else if (e.key === "ArrowLeft" && current) {
    if (current.node.disabled) return;
    e.preventDefault();
    if (current.hasChildren && current.expanded) {
      setExpanded(current.node, false);
    } else if (current.parentId) {
      const parent = rows.find((r) => r.node.id === current.parentId);
      if (parent && !parent.node.disabled) selectNode(parent.node, true);
    }
  } else if (e.key === "Enter" && current && current.hasChildren) {
    if (current.node.disabled) return;
    e.preventDefault();
    setExpanded(current.node, !current.expanded);
  }
};
</script>

<template>
  <div
    ref="treeRef"
    class="zgy-tree"
    role="tree"
    tabindex="0"
    :aria-label="ariaLabel"
    @keydown="onKeyDown"
  >
    <div
      v-for="row in flatRows"
      :key="row.node.id"
      :data-tree-id="row.node.id"
      role="treeitem"
      class="zgy-tree__row"
      :class="{
        'zgy-tree__row--selected': row.node.id === selectedKey,
        'zgy-tree__row--disabled': row.node.disabled,
      }"
      :style="{ paddingLeft: `${8 + row.depth * 16}px` }"
      :aria-selected="row.node.id === selectedKey ? 'true' : 'false'"
      :aria-expanded="row.hasChildren ? (row.expanded ? 'true' : 'false') : undefined"
      :aria-disabled="row.node.disabled ? 'true' : undefined"
      :aria-level="row.depth + 1"
      @click="onRowClick(row)"
    >
      <span
        v-for="g in row.depth"
        :key="g"
        class="zgy-tree__guide"
        :style="{ left: `${14 + (g - 1) * 16}px` }"
        aria-hidden="true"
      />
      <button
        v-if="row.hasChildren"
        type="button"
        class="zgy-tree__toggle"
        tabindex="-1"
        :aria-label="row.expanded ? 'Collapse' : 'Expand'"
        @click="onChevronClick(row, $event)"
      >
        <ZIcon
          name="chevron-right"
          :size="12"
          class="zgy-tree__chevron"
          :class="{ 'zgy-tree__chevron--open': row.expanded }"
        />
      </button>
      <span v-else class="zgy-tree__leaf-spacer" aria-hidden="true" />
      <ZIcon v-if="row.node.icon" :name="row.node.icon" :size="13" class="zgy-tree__icon" />
      <span class="zgy-tree__label">{{ row.node.label }}</span>
      <span v-if="row.node.badge !== undefined" class="zgy-tree__badge">{{ row.node.badge }}</span>
    </div>
    <div v-if="flatRows.length === 0" class="zgy-tree__empty">No matching nodes</div>
  </div>
</template>

<style scoped>
.zgy-tree {
  display: flex;
  flex-direction: column;
  padding: var(--zgy-sp-xs);
  border-radius: var(--zgy-r-control);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-field-bg);
  outline: none;
  overflow-y: auto;
}

.zgy-tree:focus-visible {
  border-color: var(--zgy-accent);
  outline: none;
}

.zgy-tree__row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 5px;
  min-height: 28px;
  padding-right: var(--zgy-sp-sm);
  border-radius: var(--zgy-r-sm);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-small);
  cursor: pointer;
  user-select: none;
}

.zgy-tree__row:hover:not(.zgy-tree__row--disabled) {
  background: var(--zgy-control-bg);
}

.zgy-tree__row--selected,
.zgy-tree__row--selected:hover {
  background: var(--zgy-selected);
}

.zgy-tree__row--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-tree__guide {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: var(--zgy-tree-guide);
  pointer-events: none;
}

.zgy-tree__toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-tree__chevron {
  transition: transform var(--zgy-dur-press) var(--zgy-ease-standard);
}

.zgy-tree__chevron--open {
  transform: rotate(90deg);
}

.zgy-tree__leaf-spacer {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.zgy-tree__icon {
  color: var(--zgy-muted);
  flex-shrink: 0;
}

.zgy-tree__label {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zgy-tree__badge {
  padding: 0 5px;
  border-radius: var(--zgy-r-pill);
  background: var(--zgy-control-bg);
  color: var(--zgy-subtle);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.zgy-tree__empty {
  padding: var(--zgy-sp-lg);
  text-align: center;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-subtle);
}
</style>
