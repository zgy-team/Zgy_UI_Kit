<script setup lang="ts">
import { computed, ref } from "vue";
import ZBadge from "./ZBadge.vue";
import ZIcon from "./ZIcon.vue";

export interface ZInspectorProps {
  title: string;
  subtitle?: string;
  badge?: string | number;
  collapsible?: boolean;
  defaultOpen?: boolean;
  dense?: boolean;
}

const props = withDefaults(defineProps<ZInspectorProps>(), {
  subtitle: undefined,
  badge: undefined,
  collapsible: true,
  defaultOpen: true,
  dense: false,
});

const open = ref(props.defaultOpen);
const isOpen = computed(() => !props.collapsible || open.value);
const toggle = () => {
  if (!props.collapsible) return;
  open.value = !open.value;
};
</script>

<template>
  <section
    class="zgy-inspector"
    :class="{
      'zgy-inspector--closed': !isOpen,
      'zgy-inspector--dense': dense,
    }"
  >
    <div class="zgy-inspector__header">
      <button
        v-if="collapsible"
        type="button"
        class="zgy-inspector__toggle"
        :aria-expanded="open ? 'true' : 'false'"
        @click="toggle"
      >
        <ZIcon :name="open ? 'chevron-down' : 'chevron-right'" :size="13" class="zgy-inspector__chev" />
        <span class="zgy-inspector__title">{{ title }}</span>
        <span v-if="subtitle" class="zgy-inspector__sub">{{ subtitle }}</span>
      </button>
      <div v-else class="zgy-inspector__static">
        <span class="zgy-inspector__title">{{ title }}</span>
        <span v-if="subtitle" class="zgy-inspector__sub">{{ subtitle }}</span>
      </div>
      <div class="zgy-inspector__actions">
        <ZBadge v-if="badge !== undefined" tone="neutral">{{ badge }}</ZBadge>
        <slot name="actions" />
      </div>
    </div>

    <div
      class="zgy-inspector__body"
      :aria-hidden="!isOpen ? 'true' : undefined"
      :inert="!isOpen ? true : undefined"
    >
      <div class="zgy-inspector__inner">
        <slot />
      </div>
    </div>
  </section>
</template>

<style scoped>
.zgy-inspector {
  display: flex;
  flex-direction: column;
  border-radius: var(--zgy-r-panel);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-glass-surface);
  overflow: hidden;
}

.zgy-inspector__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-sm);
  padding: 8px 12px;
  border-bottom: 1px solid var(--zgy-hairline);
}

.zgy-inspector--closed .zgy-inspector__header {
  border-bottom-color: transparent;
}

.zgy-inspector__toggle,
.zgy-inspector__static {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex: 1 1 auto;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  text-align: left;
}

.zgy-inspector__toggle {
  cursor: pointer;
}

.zgy-inspector__chev {
  color: var(--zgy-subtle);
  flex-shrink: 0;
}

.zgy-inspector__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-inspector__sub {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-inspector__actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.zgy-inspector__body {
  display: grid;
  grid-template-rows: 1fr;
  transition: grid-template-rows 180ms var(--zgy-ease-smooth);
}

[data-zgy-motion="reduced"] .zgy-inspector__body,
[data-zgy-quality="minimal"] .zgy-inspector__body {
  transition: none;
}

.zgy-inspector--closed .zgy-inspector__body {
  grid-template-rows: 0fr;
}

.zgy-inspector__inner {
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-sm);
  padding: 10px 12px;
}

.zgy-inspector--dense .zgy-inspector__inner {
  gap: 5px;
  padding: 7px 10px;
}

.zgy-inspector--closed .zgy-inspector__inner {
  padding-top: 0;
  padding-bottom: 0;
}
</style>
