<script setup lang="ts">
import { computed, onBeforeUnmount, provide, ref, toRef, watch } from "vue";
import { hasActiveOverlay } from "../composables/useDismiss";
import { useFocusTrap } from "../composables/useFocusTrap";
import { useZgyId } from "../composables/useId";
import { isTopModal, popModal, pushModal } from "../composables/useModalStack";
import { ZGY_OVERLAY_Z_KEY, syncPortalElementAttrs, usePortalAttrs } from "../composables/useZgyTheme";
import ZIcon from "./ZIcon.vue";

export interface ZDrawerProps {
  open: boolean;
  title?: string;
  description?: string;
  placement?: "right" | "left" | "bottom";
  size?: "sm" | "md" | "lg";
  closeOnBackdrop?: boolean;
  closeOnEscape?: boolean;
  showFooter?: boolean;
}

const props = withDefaults(defineProps<ZDrawerProps>(), {
  title: undefined,
  description: undefined,
  placement: "right",
  size: "md",
  closeOnBackdrop: true,
  closeOnEscape: true,
  showFooter: false,
});

const emit = defineEmits<{
  "update:open": [value: boolean];
  close: [];
}>();

const drawerId = Symbol("zgy-drawer");
const titleId = useZgyId("zgy-drawer-title");
const descId = useZgyId("zgy-drawer-desc");
const drawerRef = ref<HTMLElement | null>(null);
const portalAttrs = usePortalAttrs();
const openRef = toRef(props, "open");

useFocusTrap(drawerRef, openRef);
provide(
  ZGY_OVERLAY_Z_KEY,
  computed(() => 320),
);

const close = () => {
  emit("update:open", false);
  emit("close");
};

const onBackdrop = () => {
  if (hasActiveOverlay()) return;
  if (props.closeOnBackdrop) close();
};

const onGlobalKeyDown = (e: KeyboardEvent) => {
  if (!props.open || !props.closeOnEscape || e.key !== "Escape") return;
  if (!isTopModal(drawerId)) return;
  if (e.defaultPrevented || hasActiveOverlay()) return;
  e.preventDefault();
  close();
};

watch(
  openRef,
  (isOpen) => {
    if (isOpen) pushModal(drawerId);
    else popModal(drawerId);
    if (typeof document === "undefined") return;
    if (isOpen) document.addEventListener("keydown", onGlobalKeyDown, false);
    else document.removeEventListener("keydown", onGlobalKeyDown, false);
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  popModal(drawerId);
  if (typeof document !== "undefined") {
    document.removeEventListener("keydown", onGlobalKeyDown, false);
  }
});

const SIDE_SIZES = { sm: 320, md: 420, lg: 560 } as const;
const BOTTOM_SIZES = { sm: 240, md: 340, lg: 460 } as const;

const panelStyle = computed(() => {
  if (props.placement === "bottom") {
    return { height: `min(${BOTTOM_SIZES[props.size]}px, calc(100vh - 48px))` };
  }
  return { width: `min(${SIDE_SIZES[props.size]}px, calc(100vw - 32px))` };
});

const transitionName = computed(() => `zgy-drawer-${props.placement}`);
</script>

<template>
  <Teleport to="body">
    <Transition :name="transitionName" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
      <div
        v-if="open"
        class="zgy-drawer-backdrop"
        :class="`zgy-drawer-backdrop--${placement}`"
        v-bind="portalAttrs"
        @pointerdown.self="onBackdrop"
      >
        <div
          ref="drawerRef"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="!$slots.header && title ? titleId : undefined"
          :aria-describedby="!$slots.header && description ? descId : undefined"
          tabindex="-1"
          class="zgy-drawer zgy-overlay-surface"
          :class="`zgy-drawer--${placement}`"
          :style="panelStyle"
        >
          <header v-if="title || $slots.header" class="zgy-drawer__header">
            <div class="zgy-drawer__titles">
              <slot name="header">
                <h2 :id="titleId" class="zgy-drawer__title">{{ title }}</h2>
                <p v-if="description" :id="descId" class="zgy-drawer__desc">{{ description }}</p>
              </slot>
            </div>
            <button type="button" class="zgy-drawer__close" aria-label="Close drawer" @click="close">
              <ZIcon name="close" :size="15" />
            </button>
          </header>
          <div class="zgy-drawer__body">
            <slot />
          </div>
          <footer v-if="showFooter || $slots.footer" class="zgy-drawer__footer">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-drawer-backdrop {
  position: fixed;
  inset: 0;
  z-index: var(--zgy-z-modal);
  display: flex;
  background: var(--zgy-scrim);
}

.zgy-drawer-backdrop--right {
  justify-content: flex-end;
  align-items: stretch;
  padding: 10px;
}

.zgy-drawer-backdrop--left {
  justify-content: flex-start;
  align-items: stretch;
  padding: 10px;
}

.zgy-drawer-backdrop--bottom {
  flex-direction: column;
  justify-content: flex-end;
  align-items: stretch;
  padding: 10px;
}

.zgy-drawer {
  display: flex;
  flex-direction: column;
  max-width: 100%;
  max-height: 100%;
  outline: none;
  overflow: hidden;
}

.zgy-drawer--right,
.zgy-drawer--left {
  height: 100%;
}

.zgy-drawer--bottom {
  width: 100%;
}

.zgy-drawer__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--zgy-sp-md);
  padding: var(--zgy-sp-xl) var(--zgy-sp-xxl);
  border-bottom: 1px solid var(--zgy-hairline);
}

.zgy-drawer__titles {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.zgy-drawer__title {
  margin: 0;
  font-size: var(--zgy-fs-heading);
  font-weight: var(--zgy-fw-heading);
  color: var(--zgy-text);
}

.zgy-drawer__desc {
  margin: 0;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
}

.zgy-drawer__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-drawer__close:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-drawer__body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  padding: var(--zgy-sp-xxl);
}

.zgy-drawer__footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--zgy-sp-sm);
  padding: var(--zgy-sp-lg) var(--zgy-sp-xxl);
  border-top: 1px solid var(--zgy-hairline);
}
</style>
