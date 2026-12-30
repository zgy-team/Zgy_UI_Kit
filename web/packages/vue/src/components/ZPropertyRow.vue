<script setup lang="ts">
import ZIcon from "./ZIcon.vue";

export interface ZPropertyRowProps {
  label: string;
  hint?: string;
  modified?: boolean;
  resettable?: boolean;
  disabled?: boolean;
  labelWidth?: string;
}

const props = withDefaults(defineProps<ZPropertyRowProps>(), {
  hint: undefined,
  modified: false,
  resettable: false,
  disabled: false,
  labelWidth: "112px",
});

const emit = defineEmits<{
  reset: [];
}>();
</script>

<template>
  <div
    class="zgy-proprow"
    :class="{
      'zgy-proprow--modified': modified,
      'zgy-proprow--disabled': disabled,
    }"
    :style="{ '--zgy-prop-label-w': labelWidth }"
  >
    <div class="zgy-proprow__label-col" :title="hint">
      <span v-if="modified" class="zgy-proprow__dot" aria-label="Modified" />
      <span class="zgy-proprow__label">{{ label }}</span>
    </div>
    <div class="zgy-proprow__control">
      <slot />
    </div>
    <div class="zgy-proprow__tail">
      <slot name="suffix" />
      <button
        v-if="modified && resettable && !disabled"
        type="button"
        class="zgy-proprow__reset"
        aria-label="Reset property"
        title="Reset to default"
        @click="emit('reset')"
      >
        <ZIcon name="refresh" :size="12" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.zgy-proprow {
  display: grid;
  grid-template-columns: minmax(76px, var(--zgy-prop-label-w, 112px)) minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  min-height: 28px;
}

.zgy-proprow--disabled {
  color: var(--zgy-disabled);
}

.zgy-proprow__label-col {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
}

.zgy-proprow__dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--zgy-accent);
  flex-shrink: 0;
}

.zgy-proprow__label {
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-proprow--modified .zgy-proprow__label {
  color: var(--zgy-text);
  font-weight: 500;
}

.zgy-proprow__control {
  min-width: 0;
}

.zgy-proprow__tail {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 20px;
  justify-content: flex-end;
}

.zgy-proprow__reset {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-proprow__reset:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}
</style>
