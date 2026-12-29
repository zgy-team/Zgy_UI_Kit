<script setup lang="ts">
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZIcon from "../components/ZIcon.vue";

export interface ZBreadcrumbItem {
  id: string;
  label: string;
  icon?: ZgyIconName;
  disabled?: boolean;
}

export interface ZBreadcrumbProps {
  items: ZBreadcrumbItem[];
  ariaLabel?: string;
}

withDefaults(defineProps<ZBreadcrumbProps>(), {
  ariaLabel: "Hierarchy breadcrumb",
});

const emit = defineEmits<{
  select: [item: ZBreadcrumbItem, index: number];
}>();
</script>

<template>
  <nav class="zgy-breadcrumb" :aria-label="ariaLabel">
    <ol class="zgy-breadcrumb__list">
      <li v-for="(item, idx) in items" :key="item.id" class="zgy-breadcrumb__entry">
        <ZIcon
          v-if="idx > 0"
          name="chevron-right"
          :size="12"
          class="zgy-breadcrumb__sep"
        />
        <button
          type="button"
          class="zgy-breadcrumb__btn"
          :class="{ 'zgy-breadcrumb__btn--current': idx === items.length - 1 }"
          :aria-current="idx === items.length - 1 ? 'page' : undefined"
          :disabled="item.disabled"
          @click="emit('select', item, idx)"
        >
          <ZIcon v-if="item.icon" :name="item.icon" :size="13" />
          <span class="zgy-breadcrumb__label">{{ item.label }}</span>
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
</style>
