<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { useDismiss } from "../composables/useDismiss";
import { syncPortalElementAttrs, useOverlayZIndex, usePortalAttrs } from "../composables/useZgyTheme";

export interface ZPopoverProps {
  open?: boolean;
  placement?: "top" | "bottom" | "left" | "right";
  width?: number | string;
  title?: string;
  disabled?: boolean;
}

const props = withDefaults(defineProps<ZPopoverProps>(), {
  open: undefined,
  placement: "bottom",
  width: 280,
  title: undefined,
  disabled: false,
});

const emit = defineEmits<{
  "update:open": [value: boolean];
}>();

const portalAttrs = usePortalAttrs();
const overlayZ = useOverlayZIndex();
const triggerRef = ref<HTMLElement | null>(null);
const panelRef = ref<HTMLElement | null>(null);
const internalOpen = ref(false);
const style = ref<Record<string, string>>({});

const isOpen = computed(() => (props.open !== undefined ? props.open : internalOpen.value));

const setOpen = (next: boolean) => {
  if (props.open === undefined) internalOpen.value = next;
  emit("update:open", next);
};

const position = () => {
  const trigger = triggerRef.value;
  if (!trigger) return;
  const r = trigger.getBoundingClientRect();
  const panelRect = panelRef.value?.getBoundingClientRect();
  const pw = panelRect?.width ?? (typeof props.width === "number" ? props.width : 280);
  const ph = panelRect?.height ?? 160;
  const gap = 8;

  let placement = props.placement;
  if (placement === "bottom" && r.bottom + gap + ph > window.innerHeight - 8 && r.top - gap - ph >= 8) {
    placement = "top";
  } else if (placement === "top" && r.top - gap - ph < 8 && r.bottom + gap + ph <= window.innerHeight - 8) {
    placement = "bottom";
  } else if (placement === "right" && r.right + gap + pw > window.innerWidth - 8 && r.left - gap - pw >= 8) {
    placement = "left";
  } else if (placement === "left" && r.left - gap - pw < 8 && r.right + gap + pw <= window.innerWidth - 8) {
    placement = "right";
  }

  let left = r.left;
  let top = r.bottom + gap;
  if (placement === "top") {
    top = r.top - gap - ph;
  } else if (placement === "left") {
    left = r.left - gap - pw;
    top = r.top;
  } else if (placement === "right") {
    left = r.right + gap;
    top = r.top;
  }

  const maxLeft = Math.max(8, window.innerWidth - pw - 8);
  const maxTop = Math.max(8, window.innerHeight - ph - 8);
  style.value = {
    zIndex: String(overlayZ.value),
    width: typeof props.width === "number" ? `${props.width}px` : props.width,
    left: `${Math.max(8, Math.min(maxLeft, left))}px`,
    top: `${Math.max(8, Math.min(maxTop, top))}px`,
  };
};

watch(isOpen, (val) => {
  if (val) {
    position();
    nextTick(position);
  }
}, { immediate: true });

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled && isOpen.value) setOpen(false);
  },
);

const toggle = () => {
  if (props.disabled) return;
  setOpen(!isOpen.value);
};

useDismiss(isOpen, () => [triggerRef.value, panelRef.value], () => setOpen(false));
</script>

<template>
  <span ref="triggerRef" class="zgy-popover-trigger" @click="toggle">
    <slot :open="isOpen" />
  </span>
  <Teleport to="body">
    <Transition name="zgy-pop" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
      <div
        v-if="isOpen"
        ref="panelRef"
        role="dialog"
        class="zgy-popover zgy-overlay-surface"
        v-bind="portalAttrs"
        :style="style"
      >
        <div v-if="title || $slots.header" class="zgy-popover__header">
          <slot name="header">{{ title }}</slot>
        </div>
        <div class="zgy-popover__body">
          <slot name="content" :close="() => setOpen(false)" />
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-popover-trigger {
  display: inline-flex;
}

.zgy-popover {
  position: fixed;
  z-index: var(--zgy-z-dropdown);
  display: flex;
  flex-direction: column;
  max-width: calc(100vw - 16px);
  border-radius: var(--zgy-r-panel);
  overflow: hidden;
}

.zgy-popover__header {
  padding: var(--zgy-sp-md) var(--zgy-sp-lg);
  border-bottom: 1px solid var(--zgy-hairline);
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
}

.zgy-popover__body {
  padding: var(--zgy-sp-lg);
  font-size: var(--zgy-fs-body);
  color: var(--zgy-text);
}
</style>
