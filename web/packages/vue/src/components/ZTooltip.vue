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
  const tipRect = tipRef.value?.getBoundingClientRect();
  const tw = tipRect?.width ?? 160;
  const th = tipRect?.height ?? 30;
  const gap = 8;
  let placement = props.placement;

  // Smart viewport flipping when overflowing screen edges.
  if (placement === "top" && r.top - gap - th < 8 && r.bottom + gap + th <= window.innerHeight - 8) {
    placement = "bottom";
  } else if (placement === "bottom" && r.bottom + gap + th > window.innerHeight - 8 && r.top - gap - th >= 8) {
    placement = "top";
  } else if (placement === "left" && r.left - gap - tw < 8 && r.right + gap + tw <= window.innerWidth - 8) {
    placement = "right";
  } else if (placement === "right" && r.right + gap + tw > window.innerWidth - 8 && r.left - gap - tw >= 8) {
    placement = "left";
  }

  let top = r.top - gap;
  let left = r.left + r.width / 2;
  let transform = "translate(-50%, -100%)";

  if (placement === "bottom") {
    top = r.bottom + gap;
    transform = "translate(-50%, 0)";
  } else if (placement === "left") {
    top = r.top + r.height / 2;
    left = r.left - gap;
    transform = "translate(-100%, -50%)";
  } else if (placement === "right") {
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
