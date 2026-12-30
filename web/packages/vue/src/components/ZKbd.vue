<script setup lang="ts">
export interface ZKbdProps {
  keys?: string[];
  size?: "sm" | "md";
}

withDefaults(defineProps<ZKbdProps>(), {
  keys: undefined,
  size: "sm",
});
</script>

<template>
  <span v-if="keys && keys.length > 0" class="zgy-kbd-group">
    <template v-for="(key, index) in keys" :key="`${key}-${index}`">
      <span v-if="index > 0" class="zgy-kbd-sep" aria-hidden="true">+</span>
      <kbd class="zgy-kbd" :class="`zgy-kbd--${size}`">{{ key }}</kbd>
    </template>
  </span>
  <kbd v-else class="zgy-kbd" :class="`zgy-kbd--${size}`">
    <slot />
  </kbd>
</template>

<style scoped>
.zgy-kbd-group {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.zgy-kbd-sep {
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  color: var(--zgy-subtle);
}

.zgy-kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  font-family: var(--zgy-font-mono);
  font-weight: 500;
  line-height: 1;
  color: var(--zgy-muted);
  background: var(--zgy-control-bg);
  border: 1px solid var(--zgy-soft-border);
  border-radius: 5px;
  box-shadow: inset 0 -1px 0 rgba(0, 0, 0, 0.14);
  white-space: nowrap;
}

.zgy-kbd--sm {
  height: 18px;
  padding: 0 5px;
  font-size: 10px;
}

.zgy-kbd--md {
  height: 22px;
  padding: 0 7px;
  font-size: 11px;
}
</style>
