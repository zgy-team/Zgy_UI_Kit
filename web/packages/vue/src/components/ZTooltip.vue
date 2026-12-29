<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref } from "vue";
import { useZgyId } from "../composables/useId";
import { usePortalAttrs } from "../composables/useZgyTheme";

export interface ZTooltipProps {
  text: string;
  placement?: "top" | "bottom" | "left" | "right";
  delay?: number;
  disabled?: boolean;
}

const props = withDefaults(defineProps<ZTooltipProps>(), {
  placement: "top",
  delay: 280,
  disabled: false,
});

const id = useZgyId("zgy-tip");
const portalAttrs = usePortalAttrs();
const triggerRef = ref<HTMLElement | null>(null);
const tipRef = ref<HTMLElement | null>(null);
const visible = ref(false);
const style = ref<Record<string, string>>({});
let timer: ReturnType<typeof setTimeout> | null = null;

const position = () => {
  const trigger = triggerRef.value;
  if (!trigger) return;
  const r = trigger.getBoundingClientRect();
  const gap = 8;
  let top = r.top - gap;
  let left = r.left + r.width / 2;
  let transform = "translate(-50%, -100%)";

  if (props.placement === "bottom") {
    top = r.bottom + gap;
    transform = "translate(-50%, 0)";
  } else if (props.placement === "left") {
    top = r.top + r.height / 2;
    left = r.left - gap;
    transform = "translate(-100%, -50%)";
  } else if (props.placement === "right") {
    top = r.top + r.height / 2;
    left = r.right + gap;
    transform = "translate(0, -50%)";
  }

  style.value = {
    top: `${Math.max(8, Math.min(window.innerHeight - 8, top))}px`,
    left: `${Math.max(8, Math.min(window.innerWidth - 8, left))}px`,
    transform,
  };
};

const show = () => {
  if (props.disabled || !props.text) return;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => {
    visible.value = true;
    nextTick(position);
  }, props.delay);
};

const hide = () => {
  if (timer) {
    clearTimeout(timer);
    timer = null;
  }
  visible.value = false;
};

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer);
});
</script>

<template>
  <span
    ref="triggerRef"
    class="zgy-tooltip-trigger"
    :aria-describedby="visible ? id : undefined"
    @pointerenter="show"
    @pointerleave="hide"
    @focusin="show"
    @focusout="hide"
    @keydown.escape="hide"
  >
    <slot />
  </span>
  <Teleport to="body">
    <Transition name="zgy-fade">
      <div
        v-if="visible"
        :id="id"
        ref="tipRef"
        role="tooltip"
        class="zgy-tooltip zgy-overlay-surface"
        v-bind="portalAttrs"
        :style="style"
      >
        {{ text }}
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-tooltip-trigger {
  display: inline-flex;
  align-items: center;
}

.zgy-tooltip {
  position: fixed;
  z-index: var(--zgy-z-tooltip);
  max-width: 280px;
  padding: 5px 9px;
  border-radius: var(--zgy-r-lg);
  color: var(--zgy-text);
  font-size: var(--zgy-fs-small);
  line-height: 1.4;
  pointer-events: none;
  word-wrap: break-word;
}
</style>
