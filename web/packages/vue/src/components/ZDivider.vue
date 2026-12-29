<script setup lang="ts">
export interface ZDividerProps {
  orientation?: "horizontal" | "vertical";
  subtle?: boolean;
}

withDefaults(defineProps<ZDividerProps>(), {
  orientation: "horizontal",
  subtle: false,
});
</script>

<template>
  <div
    role="separator"
    :aria-orientation="orientation"
    class="zgy-divider"
    :class="[
      `zgy-divider--${orientation}`,
      { 'zgy-divider--subtle': subtle },
    ]"
  />
</template>

<style scoped>
.zgy-divider {
  background: var(--zgy-soft-border);
  flex-shrink: 0;
}

.zgy-divider--subtle {
  background: var(--zgy-hairline);
}

.zgy-divider--horizontal {
  width: 100%;
  height: 1px;
}

.zgy-divider--vertical {
  width: 1px;
  height: 100%;
  min-height: 14px;
}
</style>
