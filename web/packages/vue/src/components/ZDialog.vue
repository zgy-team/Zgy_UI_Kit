<script lang="ts">
const openDialogStack: symbol[] = [];
</script>

<script setup lang="ts">
import { computed, onBeforeUnmount, provide, ref, toRef, watch } from "vue";
import { hasActiveOverlay } from "../composables/useDismiss";
import { useFocusTrap } from "../composables/useFocusTrap";
import { ZGY_OVERLAY_Z_KEY, syncPortalElementAttrs, usePortalAttrs } from "../composables/useZgyTheme";
import { useZgyId } from "../composables/useId";
import ZButton from "./ZButton.vue";
import ZIcon from "./ZIcon.vue";

export interface ZDialogProps {
  open: boolean;
  title?: string;
  description?: string;
  size?: "sm" | "md" | "lg";
  width?: number | string;
  confirmLabel?: string;
  cancelLabel?: string;
  confirmDisabled?: boolean;
  confirmLoading?: boolean;
  danger?: boolean;
  closeOnBackdrop?: boolean;
  closeOnEscape?: boolean;
  showFooter?: boolean;
}

const props = withDefaults(defineProps<ZDialogProps>(), {
  title: undefined,
  description: undefined,
  size: "md",
  width: undefined,
  confirmLabel: "Confirm",
  cancelLabel: "Cancel",
  confirmDisabled: false,
  confirmLoading: false,
  danger: false,
  closeOnBackdrop: true,
  closeOnEscape: true,
  showFooter: true,
});

const emit = defineEmits<{
  "update:open": [value: boolean];
  confirm: [];
  cancel: [];
  close: [];
}>();

const dialogId = Symbol("zgy-dialog");
const titleId = useZgyId("zgy-dlg-title");
const descId = useZgyId("zgy-dlg-desc");
const dialogRef = ref<HTMLElement | null>(null);
const portalAttrs = usePortalAttrs();
const openRef = toRef(props, "open");

useFocusTrap(dialogRef, openRef);
// Child ZSelect / ZMenu / ZPopover portals opened inside this modal stack above the backdrop (300).
provide(
  ZGY_OVERLAY_Z_KEY,
  computed(() => 320),
);

const close = () => {
  emit("update:open", false);
  emit("close");
};

const onCancel = () => {
  emit("cancel");
  close();
};

const onConfirm = () => {
  emit("confirm");
};

const onBackdrop = () => {
  if (props.closeOnBackdrop) onCancel();
};

const pushDialog = () => {
  if (!openDialogStack.includes(dialogId)) openDialogStack.push(dialogId);
};

const popDialog = () => {
  const idx = openDialogStack.indexOf(dialogId);
  if (idx >= 0) openDialogStack.splice(idx, 1);
};

const onGlobalKeyDown = (e: KeyboardEvent) => {
  if (!props.open || !props.closeOnEscape || e.key !== "Escape") return;
  if (openDialogStack[openDialogStack.length - 1] !== dialogId) return;
  if (e.defaultPrevented || hasActiveOverlay()) return;
  e.preventDefault();
  onCancel();
};

watch(
  openRef,
  (isOpen) => {
    if (isOpen) pushDialog();
    else popDialog();
    if (typeof document === "undefined") return;
    if (isOpen) document.addEventListener("keydown", onGlobalKeyDown, false);
    else document.removeEventListener("keydown", onGlobalKeyDown, false);
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  popDialog();
  if (typeof document !== "undefined") {
    document.removeEventListener("keydown", onGlobalKeyDown, false);
  }
});

const SIZE_MAP = { sm: 380, md: 480, lg: 640 } as const;
const panelStyle = computed(() => {
  const w = props.width !== undefined ? props.width : SIZE_MAP[props.size];
  return {
    width: typeof w === "number" ? `min(${w}px, calc(100vw - 32px))` : w,
  };
});
</script>

<template>
  <Teleport to="body">
    <Transition name="zgy-modal" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
      <div
        v-if="open"
        class="zgy-dialog-backdrop"
        v-bind="portalAttrs"
        @pointerdown.self="onBackdrop"
      >
      <div
        ref="dialogRef"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="!$slots.header && title ? titleId : undefined"
        :aria-describedby="!$slots.header && description ? descId : undefined"
        tabindex="-1"
        class="zgy-dialog zgy-overlay-surface"
        :style="panelStyle"
      >
        <header v-if="title || $slots.header" class="zgy-dialog__header">
          <div class="zgy-dialog__titles">
            <slot name="header">
              <h2 :id="titleId" class="zgy-dialog__title">{{ title }}</h2>
              <p v-if="description" :id="descId" class="zgy-dialog__desc">{{ description }}</p>
            </slot>
          </div>
          <button type="button" class="zgy-dialog__close" aria-label="Close dialog" @click="onCancel">
            <ZIcon name="close" :size="14" />
          </button>
        </header>
        <div class="zgy-dialog__body">
          <slot />
        </div>
        <footer v-if="showFooter || $slots.footer" class="zgy-dialog__footer">
          <slot name="footer">
            <ZButton variant="ghost" @click="onCancel">{{ cancelLabel }}</ZButton>
            <ZButton
              :variant="danger ? 'danger' : 'primary'"
              :disabled="confirmDisabled"
              :loading="confirmLoading"
              @click="onConfirm"
            >
              {{ confirmLabel }}
            </ZButton>
          </slot>
        </footer>
      </div>
    </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-dialog-backdrop {
  position: fixed;
  inset: 0;
  z-index: var(--zgy-z-modal);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--zgy-sp-xxl);
  background: var(--zgy-scrim);
}

.zgy-dialog {
  display: flex;
  flex-direction: column;
  max-height: calc(100vh - 48px);
  border-radius: var(--zgy-r-surface);
  overflow: hidden;
  outline: none;
}

.zgy-dialog__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--zgy-sp-lg);
  padding: var(--zgy-sp-xxl) var(--zgy-sp-xxl) var(--zgy-sp-md);
}

.zgy-dialog__titles {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.zgy-dialog__title {
  margin: 0;
  font-size: var(--zgy-fs-heading);
  font-weight: var(--zgy-fw-heading);
  color: var(--zgy-text);
}

.zgy-dialog__desc {
  margin: 0;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  line-height: 1.45;
}

.zgy-dialog__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  padding: 0;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  flex-shrink: 0;
}

.zgy-dialog__close:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-dialog__body {
  padding: var(--zgy-sp-sm) var(--zgy-sp-xxl) var(--zgy-sp-xxl);
  overflow-y: auto;
  color: var(--zgy-text);
  font-size: var(--zgy-fs-body);
}

.zgy-dialog__footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--zgy-sp-sm);
  padding: var(--zgy-sp-lg) var(--zgy-sp-xxl);
  border-top: 1px solid var(--zgy-hairline);
}
</style>
