<script setup lang="ts">
import { ref, watch } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZCardProps {
  title?: string;
  subtitle?: string;
  variant?: "surface" | "inset" | "stat";
  collapsible?: boolean;
  defaultOpen?: boolean;
  padded?: boolean;
}

const props = withDefaults(defineProps<ZCardProps>(), {
  title: undefined,
  subtitle: undefined,
  variant: "surface",
  collapsible: false,
  defaultOpen: true,
  padded: true,
});

const emit = defineEmits<{
  toggle: [open: boolean];
}>();

const open = ref(props.defaultOpen);

watch(
  () => props.defaultOpen,
  (val) => {
    open.value = val;
  },
);

const toggle = () => {
  if (!props.collapsible) return;
  open.value = !open.value;
  emit("toggle", open.value);
};
</script>

<template>
  <section
    class="zgy-card"
    :class="[
      variant === 'surface' ? 'zgy-surface' : `zgy-card--${variant}`,
      { 'zgy-card--padded': padded, 'zgy-card--collapsed': !open },
    ]"
  >
    <header v-if="title || subtitle || $slots.header || $slots.actions" class="zgy-card__header">
      <button
        v-if="collapsible"
        type="button"
        class="zgy-card__toggle"
        :aria-expanded="open ? 'true' : 'false'"
        @click="toggle"
      >
        <ZIcon
          name="chevron-down"
          :size="13"
          class="zgy-card__chevron"
          :class="{ 'zgy-card__chevron--closed': !open }"
        />
        <span class="zgy-card__titles">
          <slot name="header">
            <span v-if="title" class="zgy-card__title">{{ title }}</span>
            <span v-if="subtitle" class="zgy-card__subtitle">{{ subtitle }}</span>
          </slot>
        </span>
      </button>
      <div v-else class="zgy-card__titles">
        <slot name="header">
          <span v-if="title" class="zgy-card__title">{{ title }}</span>
          <span v-if="subtitle" class="zgy-card__subtitle">{{ subtitle }}</span>
        </slot>
      </div>
      <div v-if="$slots.actions" class="zgy-card__actions">
        <slot name="actions" />
      </div>
    </header>
    <div
      class="zgy-card__collapse"
      :class="{ 'zgy-card__collapse--closed': collapsible && !open }"
      :aria-hidden="collapsible && !open ? 'true' : undefined"
      :inert="collapsible && !open ? true : undefined"
    >
      <div class="zgy-card__collapse-inner">
        <div class="zgy-card__body">
          <slot />
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.zgy-card {
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-xl);
  min-width: 0;
}

.zgy-card--padded {
  padding: var(--zgy-sp-xxl);
}

.zgy-card--inset {
  border-radius: var(--zgy-r-panel);
  background: var(--zgy-control-bg);
  border: 1px solid var(--zgy-soft-border);
}

.zgy-card--stat {
  border-radius: var(--zgy-r-panel);
  background: var(--zgy-control-bg);
  border: 1px solid transparent;
  gap: var(--zgy-sp-xs);
}

.zgy-card--collapsed {
  gap: 0;
}

.zgy-card__header {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--zgy-sp-md);
  min-width: 0;
}

.zgy-card__toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  flex: 1 1 auto;
  min-width: 0;
  padding: 2px 0;
  border: 0;
  background: transparent;
  color: inherit;
  font-family: inherit;
  text-align: left;
  cursor: pointer;
}

.zgy-card__chevron {
  color: var(--zgy-muted);
  transition: transform var(--zgy-dur-panel) var(--zgy-ease-standard);
}

.zgy-card__chevron--closed {
  transform: rotate(-90deg);
}

.zgy-card__titles {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.zgy-card__title {
  font-size: var(--zgy-fs-heading);
  font-weight: var(--zgy-fw-heading);
  line-height: var(--zgy-lh-heading);
  color: var(--zgy-text);
}

.zgy-card__subtitle {
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
}

.zgy-card__actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--zgy-sp-sm);
  flex-shrink: 0;
}

.zgy-card__collapse {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-rows: 1fr;
  opacity: 1;
  transition:
    grid-template-rows var(--zgy-dur-panel) var(--zgy-ease-standard),
    opacity var(--zgy-dur-panel) var(--zgy-ease-standard);
}

.zgy-card__collapse--closed {
  grid-template-rows: 0fr;
  opacity: 0;
  pointer-events: none;
}

.zgy-card__collapse-inner {
  overflow: hidden;
  min-height: 0;
}

.zgy-card__body {
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-lg);
  min-width: 0;
}
</style>
