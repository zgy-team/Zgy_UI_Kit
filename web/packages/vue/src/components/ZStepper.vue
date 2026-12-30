<script setup lang="ts">
import ZIcon from "./ZIcon.vue";

export interface ZStepItem {
  id: string;
  title: string;
  description?: string;
  status?: "wait" | "active" | "done" | "error";
  disabled?: boolean;
}

export interface ZStepperProps {
  steps: ZStepItem[];
  current?: number;
  orientation?: "horizontal" | "vertical";
  clickable?: boolean;
}

const props = withDefaults(defineProps<ZStepperProps>(), {
  current: 0,
  orientation: "horizontal",
  clickable: false,
});

const emit = defineEmits<{
  "update:current": [index: number];
  select: [step: ZStepItem, index: number];
}>();

const resolveStatus = (step: ZStepItem, index: number) => {
  if (step.status) return step.status;
  if (index < props.current) return "done";
  if (index === props.current) return "active";
  return "wait";
};

const onStepClick = (step: ZStepItem, index: number) => {
  if (!props.clickable || step.disabled) return;
  emit("update:current", index);
  emit("select", step, index);
};
</script>

<template>
  <ol
    class="zgy-stepper"
    :class="`zgy-stepper--${orientation}`"
    role="list"
  >
    <li
      v-for="(step, index) in steps"
      :key="step.id"
      class="zgy-step"
      :class="[
        `zgy-step--${resolveStatus(step, index)}`,
        {
          'zgy-step--clickable': clickable && !step.disabled,
          'zgy-step--disabled': step.disabled,
        },
      ]"
      :aria-current="resolveStatus(step, index) === 'active' ? 'step' : undefined"
    >
      <button
        v-if="clickable"
        type="button"
        class="zgy-step__btn"
        :disabled="step.disabled"
        @click="onStepClick(step, index)"
      >
        <span class="zgy-step__marker">
          <ZIcon v-if="resolveStatus(step, index) === 'done'" name="check" :size="12" />
          <ZIcon v-else-if="resolveStatus(step, index) === 'error'" name="close" :size="12" />
          <span v-else>{{ index + 1 }}</span>
        </span>
        <span class="zgy-step__copy">
          <span class="zgy-step__title">{{ step.title }}</span>
          <span v-if="step.description" class="zgy-step__desc">{{ step.description }}</span>
        </span>
      </button>
      <div v-else class="zgy-step__inner">
        <span class="zgy-step__marker">
          <ZIcon v-if="resolveStatus(step, index) === 'done'" name="check" :size="12" />
          <ZIcon v-else-if="resolveStatus(step, index) === 'error'" name="close" :size="12" />
          <span v-else>{{ index + 1 }}</span>
        </span>
        <span class="zgy-step__copy">
          <span class="zgy-step__title">{{ step.title }}</span>
          <span v-if="step.description" class="zgy-step__desc">{{ step.description }}</span>
        </span>
      </div>
      <span v-if="index < steps.length - 1" class="zgy-step__line" aria-hidden="true" />
    </li>
  </ol>
</template>

<style scoped>
.zgy-stepper {
  display: flex;
  list-style: none;
  margin: 0;
  padding: 0;
  gap: 8px;
}

.zgy-stepper--horizontal {
  flex-direction: row;
  flex-wrap: wrap;
  align-items: flex-start;
}

.zgy-stepper--vertical {
  flex-direction: column;
}

.zgy-step {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1 1 140px;
  min-width: 0;
}

.zgy-stepper--vertical .zgy-step {
  flex: 0 0 auto;
  flex-direction: column;
  align-items: flex-start;
}

.zgy-step__btn,
.zgy-step__inner {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 4px 6px;
  border: 0;
  border-radius: var(--zgy-r-control);
  background: transparent;
  color: inherit;
  font-family: inherit;
  text-align: left;
  min-width: 0;
}

.zgy-step__btn {
  cursor: pointer;
}

.zgy-step__btn:hover:not(:disabled) {
  background: var(--zgy-control-hover);
}

.zgy-step__btn:disabled,
.zgy-step--disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.zgy-step__marker {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-muted);
  font-family: var(--zgy-font-mono);
  font-size: 11px;
  font-weight: 600;
  flex-shrink: 0;
}

.zgy-step--active .zgy-step__marker {
  border-color: var(--zgy-accent);
  background: var(--zgy-accent);
  color: var(--zgy-accent-text);
}

.zgy-step--done .zgy-step__marker {
  border-color: var(--zgy-good);
  background: var(--zgy-good-bg);
  color: var(--zgy-good);
}

.zgy-step--error .zgy-step__marker {
  border-color: var(--zgy-danger);
  background: var(--zgy-danger-bg);
  color: var(--zgy-danger);
}

.zgy-step__copy {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.zgy-step__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-step--wait .zgy-step__title {
  color: var(--zgy-muted);
}

.zgy-step__desc {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
}

.zgy-step__line {
  flex: 1 1 20px;
  height: 1px;
  min-width: 12px;
  background: var(--zgy-hairline);
}

.zgy-stepper--vertical .zgy-step__line {
  width: 1px;
  height: 16px;
  min-width: 1px;
  margin-left: 17px;
}

.zgy-step--done .zgy-step__line {
  background: var(--zgy-good);
  opacity: 0.6;
}
</style>
