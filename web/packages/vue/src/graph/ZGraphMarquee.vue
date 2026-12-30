<script setup lang="ts">
import { computed } from "vue";

export interface ZGraphMarqueeProps {
  active: boolean;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

const props = defineProps<ZGraphMarqueeProps>();

const boxStyle = computed(() => {
  const left = Math.min(props.x1, props.x2);
  const top = Math.min(props.y1, props.y2);
  const width = Math.abs(props.x2 - props.x1);
  const height = Math.abs(props.y2 - props.y1);
  return {
    left: `${left}px`,
    top: `${top}px`,
    width: `${width}px`,
    height: `${height}px`,
  };
});
</script>

<template>
  <div v-if="active" class="zgy-gmarquee" :style="boxStyle" aria-hidden="true" />
</template>

<style scoped>
.zgy-gmarquee {
  position: absolute;
  pointer-events: none;
  z-index: 5;
  border-radius: 6px;
  border: 1px solid var(--zgy-accent);
  background: var(--zgy-focus-ring);
}
</style>
