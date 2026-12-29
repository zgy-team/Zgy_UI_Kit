<script setup lang="ts">
import { onBeforeUnmount, watch } from "vue";
import { usePortalAttrs } from "../composables/useZgyTheme";
import { dismissToast, useToast, type ZToastItem, type ZToastTone } from "../composables/useToast";
import ZIcon from "./ZIcon.vue";
import type { ZgyIconName } from "@zgy-ui/tokens";

const { toasts } = useToast();
const portalAttrs = usePortalAttrs();
const timers = new Map<number, ReturnType<typeof setTimeout>>();

const iconFor = (tone: ZToastTone): ZgyIconName => {
  if (tone === "success") return "success";
  if (tone === "warning") return "warning";
  if (tone === "danger") return "error";
  return "info";
};

const schedule = (item: ZToastItem) => {
  if (item.duration <= 0 || timers.has(item.id)) return;
  timers.set(
    item.id,
    setTimeout(() => {
      timers.delete(item.id);
      dismissToast(item.id);
    }, item.duration),
  );
};

const pause = (id: number) => {
  const timer = timers.get(id);
  if (timer) {
    clearTimeout(timer);
    timers.delete(id);
  }
};

watch(
  toasts,
  (list) => {
    const alive = new Set(list.map((i) => i.id));
    for (const [id, timer] of timers.entries()) {
      if (!alive.has(id)) {
        clearTimeout(timer);
        timers.delete(id);
      }
    }
    for (const item of list) {
      schedule(item);
    }
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  for (const timer of timers.values()) clearTimeout(timer);
  timers.clear();
});
</script>

<template>
  <Teleport to="body">
    <TransitionGroup
      v-if="toasts.length > 0"
      tag="div"
      name="zgy-toast"
      class="zgy-toasts"
      v-bind="portalAttrs"
      aria-live="polite"
    >
      <div
        v-for="item in toasts"
        :key="item.id"
        class="zgy-toast zgy-overlay-surface"
        :class="`zgy-toast--${item.tone}`"
        role="status"
        @pointerenter="pause(item.id)"
        @pointerleave="schedule(item)"
      >
        <ZIcon :name="iconFor(item.tone)" :size="15" class="zgy-toast__icon" />
        <div class="zgy-toast__content">
          <div class="zgy-toast__title">{{ item.title }}</div>
          <div v-if="item.message" class="zgy-toast__message">{{ item.message }}</div>
        </div>
        <button
          type="button"
          class="zgy-toast__close"
          aria-label="Dismiss notification"
          @click="dismissToast(item.id)"
        >
          <ZIcon name="close" :size="12" />
        </button>
      </div>
    </TransitionGroup>
  </Teleport>
</template>

<style scoped>
.zgy-toasts {
  position: fixed;
  right: var(--zgy-sp-xxl);
  bottom: var(--zgy-sp-xxl);
  z-index: var(--zgy-z-toast);
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-sm);
  max-width: min(360px, calc(100vw - 32px));
  pointer-events: none;
}

.zgy-toast {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: var(--zgy-sp-md);
  padding: var(--zgy-sp-lg) var(--zgy-sp-xl);
  border-radius: var(--zgy-r-lg);
}

.zgy-toast--success {
  border-color: var(--zgy-good-border);
}

.zgy-toast--warning {
  border-color: var(--zgy-warn-border);
}

.zgy-toast--danger {
  border-color: var(--zgy-danger-border);
}

.zgy-toast__icon {
  margin-top: 2px;
  color: var(--zgy-accent);
}

.zgy-toast--success .zgy-toast__icon {
  color: var(--zgy-good);
}

.zgy-toast--warning .zgy-toast__icon {
  color: var(--zgy-warn);
}

.zgy-toast--danger .zgy-toast__icon {
  color: var(--zgy-danger);
}

.zgy-toast__content {
  flex: 1 1 auto;
  min-width: 0;
}

.zgy-toast__title {
  font-size: var(--zgy-fs-body);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
}

.zgy-toast__message {
  margin-top: 2px;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
}

.zgy-toast__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: 0;
  border-radius: var(--zgy-r-xs);
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
}

.zgy-toast__close:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}
</style>
