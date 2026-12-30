<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useZgyId } from "../composables/useId";
import ZBadge from "./ZBadge.vue";
import ZIcon from "./ZIcon.vue";

export interface ZAccordionItem {
  id: string;
  title: string;
  subtitle?: string;
  icon?: ZgyIconName;
  badge?: string | number;
  disabled?: boolean;
}

export interface ZAccordionProps {
  items: ZAccordionItem[];
  modelValue?: string[];
  multiple?: boolean;
  dense?: boolean;
}

const props = withDefaults(defineProps<ZAccordionProps>(), {
  modelValue: undefined,
  multiple: false,
  dense: false,
});

const emit = defineEmits<{
  "update:modelValue": [ids: string[]];
  toggle: [id: string, open: boolean];
}>();

const baseId = useZgyId("zgy-acc");
const internalOpen = ref<string[]>([]);
const triggerEls = new Map<string, HTMLButtonElement>();
const setTriggerRef = (id: string, el: unknown) => {
  if (el instanceof HTMLButtonElement) triggerEls.set(id, el);
  else triggerEls.delete(id);
};

onBeforeUnmount(() => {
  triggerEls.clear();
});

const openIds = computed<string[]>(() =>
  props.modelValue !== undefined ? props.modelValue : internalOpen.value,
);

const isItemOpen = (id: string) => openIds.value.includes(id);

const headerId = (id: string) => `${baseId}-h-${id}`;
const panelId = (id: string) => `${baseId}-p-${id}`;

const toggleItem = (item: ZAccordionItem) => {
  if (item.disabled) return;
  const currentlyOpen = isItemOpen(item.id);
  let next: string[];
  if (props.multiple) {
    next = currentlyOpen
      ? openIds.value.filter((v) => v !== item.id)
      : [...openIds.value, item.id];
  } else {
    next = currentlyOpen ? [] : [item.id];
  }
  if (props.modelValue === undefined) {
    internalOpen.value = next;
  }
  emit("update:modelValue", next);
  emit("toggle", item.id, !currentlyOpen);
};

const onKeyDown = (e: KeyboardEvent, idx: number) => {
  const enabled = props.items
    .map((item, i) => ({ item, i }))
    .filter(({ item }) => !item.disabled);
  if (enabled.length === 0) return;

  const pos = enabled.findIndex(({ i }) => i === idx);
  let target = -1;
  if (e.key === "ArrowDown") target = (pos + 1) % enabled.length;
  else if (e.key === "ArrowUp") target = (pos - 1 + enabled.length) % enabled.length;
  else if (e.key === "Home") target = 0;
  else if (e.key === "End") target = enabled.length - 1;
  else return;

  e.preventDefault();
  triggerEls.get(enabled[target].item.id)?.focus();
};
</script>

<template>
  <div class="zgy-accordion" :class="{ 'zgy-accordion--dense': dense }">
    <section
      v-for="(item, idx) in items"
      :key="item.id"
      class="zgy-accordion__item"
      :class="{
        'zgy-accordion__item--open': isItemOpen(item.id),
        'zgy-accordion__item--disabled': item.disabled,
      }"
    >
      <div class="zgy-accordion__header">
        <button
          :id="headerId(item.id)"
          :ref="(el) => setTriggerRef(item.id, el)"
          type="button"
          class="zgy-accordion__trigger"
          :aria-expanded="isItemOpen(item.id) ? 'true' : 'false'"
          :aria-controls="panelId(item.id)"
          :disabled="item.disabled"
          @click="toggleItem(item)"
          @keydown="onKeyDown($event, idx)"
        >
          <ZIcon
            :name="isItemOpen(item.id) ? 'chevron-down' : 'chevron-right'"
            :size="13"
            class="zgy-accordion__chev"
          />
          <ZIcon v-if="item.icon" :name="item.icon" :size="14" class="zgy-accordion__icon" />
          <span class="zgy-accordion__titles">
            <span class="zgy-accordion__title">{{ item.title }}</span>
            <span v-if="item.subtitle" class="zgy-accordion__sub">{{ item.subtitle }}</span>
          </span>
        </button>
        <div class="zgy-accordion__actions">
          <ZBadge v-if="item.badge !== undefined" tone="neutral">{{ item.badge }}</ZBadge>
          <slot name="actions" :item="item" :open="isItemOpen(item.id)" />
        </div>
      </div>

      <div
        :id="panelId(item.id)"
        class="zgy-accordion__panel"
        role="region"
        :aria-labelledby="headerId(item.id)"
        :aria-hidden="!isItemOpen(item.id) ? 'true' : undefined"
        :inert="!isItemOpen(item.id) ? true : undefined"
      >
        <div class="zgy-accordion__inner">
          <slot :name="`item-${item.id}`" :item="item" :open="isItemOpen(item.id)">
            <slot :item="item" :open="isItemOpen(item.id)" />
          </slot>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.zgy-accordion {
  display: flex;
  flex-direction: column;
  border-radius: var(--zgy-r-panel);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-glass-surface);
  overflow: hidden;
  box-sizing: border-box;
  max-width: 100%;
}

.zgy-accordion__item + .zgy-accordion__item {
  border-top: 1px solid var(--zgy-hairline);
}

.zgy-accordion__item--disabled {
  opacity: 0.6;
}

.zgy-accordion__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-sm);
  padding: 9px 12px;
}

.zgy-accordion--dense .zgy-accordion__header {
  padding: 6px 10px;
}

.zgy-accordion__trigger {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  flex: 1 1 auto;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  text-align: left;
  cursor: pointer;
}

.zgy-accordion__trigger:disabled {
  cursor: not-allowed;
  color: var(--zgy-disabled);
}

.zgy-accordion__chev,
.zgy-accordion__icon {
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-accordion__titles {
  display: inline-flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
  overflow: hidden;
}

.zgy-accordion__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: inherit;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-accordion__sub {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-accordion__actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.zgy-accordion__panel {
  display: grid;
  grid-template-rows: 0fr;
  transition: grid-template-rows 180ms var(--zgy-ease-smooth);
}

.zgy-accordion__item--open > .zgy-accordion__panel {
  grid-template-rows: 1fr;
}

.zgy-accordion__inner {
  overflow: hidden;
  padding: 0 12px;
  color: var(--zgy-muted);
  font-size: var(--zgy-fs-small);
}

.zgy-accordion__item--open > .zgy-accordion__panel > .zgy-accordion__inner {
  padding-bottom: 10px;
}

.zgy-accordion--dense .zgy-accordion__inner {
  padding-left: 10px;
  padding-right: 10px;
}

.zgy-accordion--dense .zgy-accordion__item--open > .zgy-accordion__panel > .zgy-accordion__inner {
  padding-bottom: 8px;
}

[data-zgy-motion="reduced"] .zgy-accordion__panel,
[data-zgy-quality="minimal"] .zgy-accordion__panel {
  transition: none;
}
</style>
