<script setup lang="ts">
export interface ZToolbarProps {
  elevated?: boolean;
  wrap?: boolean;
  ariaLabel?: string;
}

withDefaults(defineProps<ZToolbarProps>(), {
  elevated: true,
  wrap: true,
  ariaLabel: "Toolbar",
});
</script>

<template>
  <div
    role="toolbar"
    :aria-label="ariaLabel"
    class="zgy-toolbar"
    :class="[
      { 'zgy-surface': elevated, 'zgy-toolbar--flat': !elevated, 'zgy-toolbar--wrap': wrap },
    ]"
  >
    <div v-if="$slots.start || $slots.default" class="zgy-toolbar__group">
      <slot name="start" />
      <slot />
    </div>
    <div v-if="$slots.end" class="zgy-toolbar__group zgy-toolbar__end">
      <slot name="end" />
    </div>
  </div>
</template>

<style scoped>
.zgy-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--zgy-sp-md);
  min-height: 44px;
  padding: var(--zgy-sp-sm) var(--zgy-sp-lg);
  border-radius: var(--zgy-r-panel);
}

.zgy-toolbar--flat {
  background: var(--zgy-surface);
  border: 1px solid var(--zgy-soft-border);
}

.zgy-toolbar--wrap {
  flex-wrap: wrap;
}

.zgy-toolbar__group {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--zgy-sp-sm);
  min-width: 0;
}

.zgy-toolbar__end {
  margin-left: auto;
}
</style>
