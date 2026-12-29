<script setup lang="ts">
import { computed } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "../components/ZIcon.vue";
import ZMenu, { type ZMenuItem } from "../components/ZMenu.vue";

export interface ZBreadcrumbItem {
  id: string;
  label: string;
  icon?: ZgyIconName;
  disabled?: boolean;
}

export interface ZBreadcrumbProps {
  items: ZBreadcrumbItem[];
  maxItems?: number;
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZBreadcrumbProps>(), {
  maxItems: 0,
  ariaLabel: "Hierarchy breadcrumb",
});

const emit = defineEmits<{
  select: [item: ZBreadcrumbItem, index: number];
}>();

const isCollapsed = computed(() => props.maxItems >= 3 && props.items.length > props.maxItems);

const headItem = computed(() =>
  isCollapsed.value ? { item: props.items[0], index: 0 } : null,
);

const hiddenItems = computed(() => {
  if (!isCollapsed.value) return [];
  const keepTail = Math.max(1, props.maxItems - 2);
  const endIdx = props.items.length - keepTail;
  return props.items.slice(1, endIdx).map((item, offset) => ({ item, index: offset + 1 }));
});

const hiddenMenuItems = computed<ZMenuItem[]>(() =>
  hiddenItems.value.map(({ item, index }) => ({
    id: `${index}:${item.id}`,
    label: item.label,
    icon: item.icon,
    disabled: item.disabled,
  })),
);

const tailItems = computed(() => {
  if (!isCollapsed.value) {
    return props.items.map((item, index) => ({ item, index }));
  }
  const keepTail = Math.max(1, props.maxItems - 2);
  const startIdx = props.items.length - keepTail;
  return props.items.slice(startIdx).map((item, offset) => ({ item, index: startIdx + offset }));
});

const onOverflowSelect = (menuItem: ZMenuItem) => {
  const idx = Number.parseInt(menuItem.id.split(":")[0], 10);
  const target = props.items[idx];
  if (target) emit("select", target, idx);
};
</script>

<template>
  <nav class="zgy-breadcrumb" :aria-label="ariaLabel">
    <ol class="zgy-breadcrumb__list">
      <li v-if="headItem" class="zgy-breadcrumb__entry">
        <button
          type="button"
          class="zgy-breadcrumb__btn"
          :disabled="headItem.item.disabled"
          @click="emit('select', headItem.item, headItem.index)"
        >
          <ZIcon v-if="headItem.item.icon" :name="headItem.item.icon" :size="13" />
          <span class="zgy-breadcrumb__label">{{ headItem.item.label }}</span>
        </button>
      </li>
      <li v-if="isCollapsed" class="zgy-breadcrumb__entry">
        <ZIcon name="chevron-right" :size="12" class="zgy-breadcrumb__sep" />
        <ZMenu :items="hiddenMenuItems" @select="onOverflowSelect">
          <button type="button" class="zgy-breadcrumb__btn zgy-breadcrumb__ellipsis" aria-label="More path levels">
            …
          </button>
        </ZMenu>
      </li>
      <li
        v-for="entry in tailItems"
        :key="entry.item.id"
        class="zgy-breadcrumb__entry"
      >
        <ZIcon
          v-if="entry.index > 0"
          name="chevron-right"
          :size="12"
          class="zgy-breadcrumb__sep"
        />
        <button
          type="button"
          class="zgy-breadcrumb__btn"
          :class="{ 'zgy-breadcrumb__btn--current': entry.index === items.length - 1 }"
          :aria-current="entry.index === items.length - 1 ? 'page' : undefined"
          :disabled="entry.item.disabled"
          @click="emit('select', entry.item, entry.index)"
        >
          <ZIcon v-if="entry.item.icon" :name="entry.item.icon" :size="13" />
          <span class="zgy-breadcrumb__label">{{ entry.item.label }}</span>
        </button>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.zgy-breadcrumb {
  min-width: 0;
  overflow-x: auto;
}

.zgy-breadcrumb__list {
  display: flex;
  align-items: center;
  gap: 2px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.zgy-breadcrumb__entry {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  min-width: 0;
}

.zgy-breadcrumb__sep {
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-breadcrumb__btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 180px;
  padding: 3px 7px;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-small);
  cursor: pointer;
  white-space: nowrap;
}

.zgy-breadcrumb__btn:hover:not(:disabled) {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-breadcrumb__btn--current {
  color: var(--zgy-text);
  font-weight: var(--zgy-fw-section);
}

.zgy-breadcrumb__btn:disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-breadcrumb__label {
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-breadcrumb__ellipsis {
  padding: 3px 6px;
  font-weight: 700;
}
</style>
