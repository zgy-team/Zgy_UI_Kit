<script setup lang="ts">
import { onBeforeUnmount, reactive, watch } from "vue";
import { usePortalAttrs } from "../composables/useZgyTheme";
import { dismissToast, useToast, type ZToastItem, type ZToastTone } from "../composables/useToast";
import ZIcon from "./ZIcon.vue";
import type { ZgyIconName } from "@zgy-ui/tokens";

const { toasts } = useToast();
const portalAttrs = usePortalAttrs();
const timers = new Map<number, ReturnType<typeof setTimeout>>();
const timingMap = new Map<number, { remaining: number; startedAt: number }>();
const pausedMap = reactive<Record<number, boolean>>({});

const iconFor = (tone: ZToastTone): ZgyIconName => {
  if (tone === "success") return "success";
  if (tone === "warning") return "warning";
  if (tone === "danger") return "error";
  return "info";
};

const schedule = (item: ZToastItem) => {
  pausedMap[item.id] = false;
  if (item.duration <= 0 || timers.has(item.id)) return;
  const state = timingMap.get(item.id) ?? { remaining: item.duration, startedAt: Date.now() };
  state.startedAt = Date.now();
  timingMap.set(item.id, state);
  const delay = Math.max(0, state.remaining);
  timers.set(
    item.id,
    setTimeout(() => {
      timers.delete(item.id);
      timingMap.delete(item.id);
      delete pausedMap[item.id];
      dismissToast(item.id);
    }, delay),
  );
};

const pause = (id: number) => {
  pausedMap[id] = true;
  const timer = timers.get(id);
  if (timer) {
    clearTimeout(timer);
    timers.delete(id);
  }
  const state = timingMap.get(id);
  if (state) {
    state.remaining = Math.max(0, state.remaining - (Date.now() - state.startedAt));
  }
};

const runAction = (item: ZToastItem) => {
  item.action?.onClick();
  dismissToast(item.id);
};

watch(
  toasts,
  (list) => {
    const alive = new Set(list.map((i) => i.id));
    for (const [id, timer] of timers.entries()) {
      if (!alive.has(id)) {
        clearTimeout(timer);
        timers.delete(id);
        timingMap.delete(id);
        delete pausedMap[id];
      }
    }
    for (const id of Array.from(timingMap.keys())) {
      if (!alive.has(id)) timingMap.delete(id);
    }
    for (const item of list) {
      if (!pausedMap[item.id] && !timers.has(item.id)) {
        schedule(item);
      }
    }
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  for (const timer of timers.values()) clearTimeout(timer);
  timers.clear();
  timingMap.clear();
});
</script>

<template>
  <Teleport to="body">
    <TransitionGroup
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
        :class="[`zgy-toast--${item.tone}`, { 'zgy-toast--paused': pausedMap[item.id] }]"
        role="status"
        @pointerenter="pause(item.id)"
        @pointerleave="schedule(item)"
      >
        <ZIcon :name="iconFor(item.tone)" :size="15" class="zgy-toast__icon" />
        <div class="zgy-toast__content">
          <div class="zgy-toast__title">{{ item.title }}</div>
          <div v-if="item.message" class="zgy-toast__message">{{ item.message }}</div>
          <button
            v-if="item.action"
            type="button"
            class="zgy-toast__action"
            @click="runAction(item)"
          >
            {{ item.action.label }}
          </button>
        </div>
        <button
          type="button"
          class="zgy-toast__close"
          aria-label="Dismiss notification"
          @click="dismissToast(item.id)"
        >
          <ZIcon name="close" :size="12" />
        </button>
        <span
          v-if="item.duration > 0"
          class="zgy-toast__life"
          :style="{ animationDuration: `${item.duration}ms` }"
          aria-hidden="true"
        />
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
  position: relative;
  overflow: hidden;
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
  flex-shrink: 0;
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

.zgy-toast__action {
  margin-top: 6px;
  padding: 2px 8px;
  border-radius: var(--zgy-r-sm);
  border: 1px solid var(--zgy-soft-border);
  background: var(--zgy-control-bg);
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-caption);
  font-weight: 600;
  cursor: pointer;
}

.zgy-toast__action:hover {
  border-color: var(--zgy-accent);
  background: var(--zgy-selected);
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
  flex-shrink: 0;
}

.zgy-toast__close:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-toast__life {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 2px;
  background: var(--zgy-accent);
  opacity: 0.55;
  transform-origin: left center;
  animation: zgy-toast-countdown linear forwards;
  pointer-events: none;
}

.zgy-toast--success .zgy-toast__life {
  background: var(--zgy-good);
}

.zgy-toast--warning .zgy-toast__life {
  background: var(--zgy-warn);
}

.zgy-toast--danger .zgy-toast__life {
  background: var(--zgy-danger);
}

.zgy-toast--paused .zgy-toast__life {
  animation-play-state: paused;
}

@keyframes zgy-toast-countdown {
  from { transform: scaleX(1); }
  to { transform: scaleX(0); }
}

[data-zgy-motion="reduced"] .zgy-toast__life,
[data-zgy-quality="minimal"] .zgy-toast__life {
  animation: none;
}

[data-zgy-motion="reduced"] .zgy-toast-move,
[data-zgy-quality="minimal"] .zgy-toast-move {
  transition: none;
}
</style>
