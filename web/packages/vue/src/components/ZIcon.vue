<script setup lang="ts">
import { computed } from "vue";
import { ZGY_ICONS, type ZgyIconName } from "@zgy-ui/tokens";

export interface ZIconProps {
  name: ZgyIconName;
  size?: number | string;
  strokeWidth?: number | string;
  label?: string;
}

const props = withDefaults(defineProps<ZIconProps>(), {
  size: 15,
  strokeWidth: 1.5,
  label: undefined,
});

const markup = computed(() => ZGY_ICONS[props.name] ?? "");
const pixelSize = computed(() =>
  typeof props.size === "number" ? `${props.size}px` : props.size,
);
</script>

<template>
  <svg
    class="zgy-icon"
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 16 16"
    fill="none"
    stroke="currentColor"
    :stroke-width="strokeWidth"
    stroke-linecap="round"
    stroke-linejoin="round"
    :width="pixelSize"
    :height="pixelSize"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
    v-html="markup"
  />
</template>

<style scoped>
.zgy-icon {
  display: inline-block;
  flex-shrink: 0;
  vertical-align: middle;
}
</style>
