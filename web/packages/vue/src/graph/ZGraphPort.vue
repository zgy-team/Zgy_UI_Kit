<script setup lang="ts">
import { computed } from "vue";

export type ZGraphPortTone = "data" | "exec" | "num" | "text" | "object";
export type ZGraphPortShape = "circle" | "square" | "diamond";

export interface ZGraphPortProps {
  id: string;
  direction: "input" | "output";
  label?: string;
  typeLabel?: string;
  tone?: ZGraphPortTone;
  shape?: ZGraphPortShape;
  color?: string;
  multi?: boolean;
  connected?: boolean;
  compatible?: boolean;
  incompatible?: boolean;
  disabled?: boolean;
}

const props = withDefaults(defineProps<ZGraphPortProps>(), {
  label: undefined,
  typeLabel: undefined,
  tone: "data",
  shape: "circle",
  color: undefined,
  multi: false,
  connected: false,
  compatible: false,
  incompatible: false,
  disabled: false,
});

const emit = defineEmits<{
  "connect-start": [id: string, event: PointerEvent];
  "connect-end": [id: string, event: PointerEvent];
  "hover-start": [id: string];
  "hover-end": [id: string];
}>();

const socketStyle = computed(() => ({
  "--zgy-port-color": props.color || `var(--zgy-port-${props.tone})`,
}));
</script>

<template>
  <div
    class="zgy-gport"
    :class="[
      `zgy-gport--${direction}`,
      {
        'zgy-gport--connected': connected,
        'zgy-gport--compatible': compatible,
        'zgy-gport--incompatible': incompatible,
        'zgy-gport--disabled': disabled,
      },
    ]"
    :style="socketStyle"
    :data-port-id="id"
    :data-port-direction="direction"
  >
    <button
      type="button"
      class="zgy-gport__socket"
      :class="[`zgy-gport__socket--${shape}`, { 'zgy-gport__socket--multi': multi }]"
      :aria-label="label || `${direction} port ${id}`"
      :disabled="disabled"
      @pointerdown.stop="$event.button === 0 && emit('connect-start', id, $event)"
      @pointerup.stop="$event.button === 0 && emit('connect-end', id, $event)"
      @pointerenter="!disabled && emit('hover-start', id)"
      @pointerleave="!disabled && emit('hover-end', id)"
    />
    <span v-if="label" class="zgy-gport__label" :title="label">{{ label }}</span>
    <span v-if="typeLabel" class="zgy-gport__type" :title="typeLabel">{{ typeLabel }}</span>
  </div>
</template>

<style scoped>
.zgy-gport {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  max-width: 100%;
  min-height: 20px;
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-muted);
}

.zgy-gport--input {
  flex-direction: row;
  padding-right: 6px;
}

.zgy-gport--output {
  flex-direction: row-reverse;
  padding-left: 6px;
}

.zgy-gport--disabled {
  opacity: 0.45;
}

.zgy-gport__socket {
  position: relative;
  width: 11px;
  height: 11px;
  padding: 0;
  flex-shrink: 0;
  border: 2px solid var(--zgy-port-color);
  background: var(--zgy-base);
  cursor: crosshair;
  transition: transform var(--zgy-dur-press) var(--zgy-ease-standard);
}

.zgy-gport--input .zgy-gport__socket {
  margin-left: -6px;
}

.zgy-gport--output .zgy-gport__socket {
  margin-right: -6px;
}

.zgy-gport__socket--circle {
  border-radius: 50%;
}

.zgy-gport__socket--square {
  border-radius: 2px;
}

.zgy-gport__socket--diamond {
  border-radius: 2px;
  transform: rotate(45deg);
}

.zgy-gport__socket--multi {
  height: 18px;
  border-radius: 999px;
}

.zgy-gport__type {
  min-width: 0;
  max-width: 96px;
  padding: 0 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex-shrink: 1;
  border-radius: 3px;
  background: var(--zgy-control-bg);
  color: var(--zgy-subtle);
  font-family: var(--zgy-font-mono);
  font-size: 9px;
  line-height: 1.5;
}

.zgy-gport--connected .zgy-gport__socket {
  background: var(--zgy-port-color);
}

.zgy-gport__socket:hover:not(:disabled) {
  transform: scale(1.22);
}

.zgy-gport__socket--diamond:hover:not(:disabled) {
  transform: rotate(45deg) scale(1.18);
}

.zgy-gport--compatible .zgy-gport__socket {
  box-shadow: 0 0 0 3px rgba(111, 168, 142, 0.35);
}

.zgy-gport--incompatible .zgy-gport__socket {
  border-color: var(--zgy-danger);
  opacity: 0.6;
}

.zgy-gport__label {
  min-width: 24px;
  flex-shrink: 0.4;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
