<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useSpring } from "../composables/useSpring";
import ZIcon from "./ZIcon.vue";

export interface ZTabItem {
  id: string;
  label: string;
  icon?: ZgyIconName;
  disabled?: boolean;
}

export interface ZTabsProps {
  items: ZTabItem[];
  modelValue: string;
  variant?: "line" | "segment";
  ariaLabel?: string;
}

const props = withDefaults(defineProps<ZTabsProps>(), {
  variant: "line",
  ariaLabel: "Tabs",
});

const emit = defineEmits<{
  "update:modelValue": [id: string];
  change: [id: string];
}>();

const listRef = ref<HTMLElement | null>(null);
const tabRefs = ref<Array<HTMLButtonElement | null>>([]);
let ro: ResizeObserver | null = null;
let roRaf = 0;
const thumbReady = ref(false);
const focusableIdx = computed(() => {
  const matched = props.items.findIndex((t) => t.id === props.modelValue && !t.disabled);
  if (matched >= 0) return matched;
  return props.items.findIndex((t) => !t.disabled);
});
const springX = useSpring(0, { stiffness: 420, damping: 32 });
const springW = useSpring(0, { stiffness: 420, damping: 32 });

const thumbStyle = computed(() => {
  const stretch = 1 + Math.min(0.08, Math.abs(springX.velocity.value) * 0.00016);
  return {
    opacity: thumbReady.value ? "1" : "0",
    width: `${springW.value.value.toFixed(2)}px`,
    transform: `translate3d(${springX.value.value.toFixed(2)}px, 0, 0) scaleX(${stretch.toFixed(3)})`,
  };
});

const updateThumb = (immediate = false) => {
  const idx = props.items.findIndex((t) => t.id === props.modelValue);
  const el = idx >= 0 ? tabRefs.value[idx] : null;
  if (!el) {
    thumbReady.value = false;
    return;
  }
  if (immediate || !thumbReady.value) {
    springX.jump(el.offsetLeft);
    springW.jump(el.offsetWidth);
    thumbReady.value = true;
  } else {
    springX.set(el.offsetLeft);
    springW.set(el.offsetWidth);
    el.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }
};

onMounted(() => {
  nextTick(() => updateThumb(true));
  if (typeof ResizeObserver !== "undefined" && listRef.value) {
    ro = new ResizeObserver(() => {
      if (roRaf) return;
      roRaf = requestAnimationFrame(() => {
        roRaf = 0;
        updateThumb(true);
      });
    });
    ro.observe(listRef.value);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
  if (roRaf) {
    cancelAnimationFrame(roRaf);
    roRaf = 0;
  }
});

watch(
  () => [props.modelValue, props.variant, props.items.map((t) => `${t.id}:${t.label}`).join("|")],
  () => nextTick(() => updateThumb(false)),
);

const select = (item: ZTabItem) => {
  if (item.disabled) return;
  emit("update:modelValue", item.id);
  emit("change", item.id);
};

const onKeyDown = (e: KeyboardEvent, idx: number) => {
  const enabled = props.items
    .map((item, i) => ({ item, i }))
    .filter(({ item }) => !item.disabled);
  if (enabled.length === 0) return;

  const pos = enabled.findIndex(({ i }) => i === idx);
  let target = -1;
  if (e.key === "ArrowRight") target = (pos + 1) % enabled.length;
  else if (e.key === "ArrowLeft") target = (pos - 1 + enabled.length) % enabled.length;
  else if (e.key === "Home") target = 0;
  else if (e.key === "End") target = enabled.length - 1;
  else return;

  e.preventDefault();
  const next = enabled[target];
  tabRefs.value[next.i]?.focus();
  select(next.item);
};
</script>

<template>
  <div class="zgy-tabs" :class="`zgy-tabs--${variant}`">
    <div ref="listRef" class="zgy-tabs__list" role="tablist" :aria-label="ariaLabel">
      <div
        class="zgy-tabs__thumb"
        :class="{ 'zgy-tabs__thumb--ready': thumbReady }"
        :style="thumbStyle"
        aria-hidden="true"
      />
      <button
        v-for="(item, idx) in items"
        :key="item.id"
        :ref="(el) => (tabRefs[idx] = el as HTMLButtonElement | null)"
        type="button"
        role="tab"
        class="zgy-tabs__tab"
        :class="{ 'zgy-tabs__tab--active': item.id === modelValue }"
        :aria-selected="item.id === modelValue ? 'true' : 'false'"
        :tabindex="idx === focusableIdx ? 0 : -1"
        :disabled="item.disabled"
        @click="select(item)"
        @keydown="onKeyDown($event, idx)"
      >
        <ZIcon v-if="item.icon" :name="item.icon" :size="14" />
        <span>{{ item.label }}</span>
      </button>
    </div>
    <div v-if="$slots.default" class="zgy-tabs__panel" role="tabpanel">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.zgy-tabs {
  display: flex;
  flex-direction: column;
  gap: var(--zgy-sp-md);
  min-width: 0;
}

.zgy-tabs__list {
  position: relative;
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  overflow-x: auto;
}

.zgy-tabs--line > .zgy-tabs__list {
  width: 100%;
  border-bottom: 1px solid var(--zgy-soft-border);
  gap: var(--zgy-sp-xxs);
}

.zgy-tabs--segment > .zgy-tabs__list {
  padding: 3px;
  gap: 2px;
  border-radius: var(--zgy-r-control);
  background: var(--zgy-input);
  border: 1px solid var(--zgy-soft-border);
  align-self: flex-start;
}

.zgy-tabs__thumb {
  position: absolute;
  left: 0;
  pointer-events: none;
  will-change: transform, width;
  transition: opacity 150ms var(--zgy-ease-smooth);
}

.zgy-tabs--line > .zgy-tabs__list > .zgy-tabs__thumb {
  bottom: 0;
  height: 2px;
  background: var(--zgy-accent);
  border-radius: 1px;
}

.zgy-tabs--segment > .zgy-tabs__list > .zgy-tabs__thumb {
  top: 3px;
  bottom: 3px;
  height: auto;
  border-radius: var(--zgy-r-sm);
  background: var(--zgy-panel);
  border: 1px solid var(--zgy-border);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.zgy-tabs__tab {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  padding: var(--zgy-ctrl-tab-pad-y) var(--zgy-ctrl-tab-pad-x);
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-muted);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  flex-shrink: 0;
  transition: color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-tabs--segment > .zgy-tabs__list > .zgy-tabs__tab {
  min-height: 26px;
  padding: 2px 12px;
  font-size: var(--zgy-fs-small);
}

.zgy-tabs__tab:hover:not(:disabled) {
  color: var(--zgy-text);
}

.zgy-tabs__tab--active {
  color: var(--zgy-text);
  font-weight: var(--zgy-fw-section);
}

.zgy-tabs__tab:disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-tabs__panel {
  min-width: 0;
}
</style>
