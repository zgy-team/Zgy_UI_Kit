<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useZgyId } from "../composables/useId";
import { syncPortalElementAttrs, useOverlayZIndex, usePortalAttrs } from "../composables/useZgyTheme";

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
const overlayZ = useOverlayZIndex();
const triggerRef = ref<HTMLElement | null>(null);
const tipRef = ref<HTMLElement | null>(null);
const visible = ref(false);
const style = ref<Record<string, string>>({});
let timer: ReturnType<typeof setTimeout> | null = null;
let scrollBound = false;

const position = () => {
  const trigger = triggerRef.value;
  if (!trigger) return;
  const r = trigger.getBoundingClientRect();
  const tipRect = tipRef.value?.getBoundingClientRect();
  const tw = tipRect && tipRect.width > 0 ? tipRect.width : 160;
  const th = tipRect && tipRect.height > 0 ? tipRect.height : 30;
  const gap = 8;
  let placement = props.placement;

  if (placement === "top" && r.top - gap - th < 8 && r.bottom + gap + th <= window.innerHeight - 8) {
    placement = "bottom";
  } else if (placement === "bottom" && r.bottom + gap + th > window.innerHeight - 8 && r.top - gap - th >= 8) {
    placement = "top";
  } else if (placement === "left" && r.left - gap - tw < 8 && r.right + gap + tw <= window.innerWidth - 8) {
    placement = "right";
  } else if (placement === "right" && r.right + gap + tw > window.innerWidth - 8 && r.left - gap - tw >= 8) {
    placement = "left";
  }

  let left = r.left + r.width / 2 - tw / 2;
  let top = r.top - gap - th;

  if (placement === "bottom") {
    top = r.bottom + gap;
  } else if (placement === "left") {
    left = r.left - gap - tw;
    top = r.top + r.height / 2 - th / 2;
  } else if (placement === "right") {
    left = r.right + gap;
    top = r.top + r.height / 2 - th / 2;
  }

  const maxLeft = Math.max(8, window.innerWidth - tw - 8);
  const maxTop = Math.max(8, window.innerHeight - th - 8);
  style.value = {
    zIndex: String(Math.max(400, overlayZ.value + 100)),
    top: `${Math.max(8, Math.min(maxTop, top))}px`,
    left: `${Math.max(8, Math.min(maxLeft, left))}px`,
    transform: "",
  };
};

const unbindViewportListeners = () => {
  if (!scrollBound || typeof window === "undefined") return;
  window.removeEventListener("scroll", hide, true);
  window.removeEventListener("resize", hide);
  scrollBound = false;
};

const bindViewportListeners = () => {
  if (scrollBound || typeof window === "undefined") return;
  window.addEventListener("scroll", hide, { capture: true, passive: true });
  window.addEventListener("resize", hide, { passive: true });
  scrollBound = true;
};

const show = () => {
  if (props.disabled || !props.text) return;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => {
    position();
    visible.value = true;
    bindViewportListeners();
    nextTick(position);
  }, props.delay);
};

function hide() {
  if (timer) {
    clearTimeout(timer);
    timer = null;
  }
  visible.value = false;
  unbindViewportListeners();
}

watch(
  () => props.disabled || !props.text,
  (shouldHide) => {
    if (shouldHide) hide();
  },
);

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer);
  unbindViewportListeners();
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
    <Transition name="zgy-fade" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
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
