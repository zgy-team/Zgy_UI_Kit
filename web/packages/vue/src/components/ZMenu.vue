<script setup lang="ts">
import { nextTick, ref } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useDismiss } from "../composables/useDismiss";
import { usePortalAttrs } from "../composables/useZgyTheme";
import ZIcon from "./ZIcon.vue";

export interface ZMenuItem {
  id: string;
  label?: string;
  icon?: ZgyIconName;
  shortcut?: string;
  disabled?: boolean;
  checked?: boolean;
  separator?: boolean;
  danger?: boolean;
  children?: ZMenuItem[];
}

export interface ZMenuProps {
  items: ZMenuItem[];
  align?: "start" | "end";
}

const props = withDefaults(defineProps<ZMenuProps>(), {
  align: "start",
});

const emit = defineEmits<{
  select: [item: ZMenuItem];
}>();

const portalAttrs = usePortalAttrs();
const triggerRef = ref<HTMLElement | null>(null);
const menuRef = ref<HTMLElement | null>(null);
const open = ref(false);
const style = ref<Record<string, string>>({});
const activeIdx = ref(-1);

const placeAt = (x: number, y: number, width = 200) => {
  const safeX = Math.max(8, Math.min(window.innerWidth - width - 8, x));
  const safeY = Math.max(8, Math.min(window.innerHeight - 160, y));
  style.value = { left: `${safeX}px`, top: `${safeY}px`, minWidth: `${width}px` };
};

const close = () => {
  open.value = false;
  activeIdx.value = -1;
};

const openFromTrigger = () => {
  const el = triggerRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  open.value = true;
  nextTick(() => {
    const x = props.align === "end" ? r.right - 200 : r.left;
    placeAt(x, r.bottom + 4, 200);
    activeIdx.value = props.items.findIndex((i) => !i.separator && !i.disabled);
  });
};

const openAt = (x: number, y: number) => {
  open.value = true;
  nextTick(() => {
    placeAt(x, y, 200);
    activeIdx.value = props.items.findIndex((i) => !i.separator && !i.disabled);
  });
};

const toggle = () => {
  if (open.value) close();
  else openFromTrigger();
};

const pick = (item: ZMenuItem) => {
  if (item.disabled || item.separator) return;
  emit("select", item);
  close();
};

const onKeyDown = (e: KeyboardEvent) => {
  const valid = props.items
    .map((item, i) => ({ item, i }))
    .filter(({ item }) => !item.separator && !item.disabled);
  if (valid.length === 0) return;

  const pos = valid.findIndex(({ i }) => i === activeIdx.value);
  if (e.key === "ArrowDown") {
    e.preventDefault();
    activeIdx.value = valid[(pos + 1) % valid.length].i;
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    activeIdx.value = valid[(pos - 1 + valid.length) % valid.length].i;
  } else if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    const target = props.items[activeIdx.value];
    if (target) pick(target);
  } else if (e.key === "Escape") {
    e.preventDefault();
    close();
  }
};

useDismiss(open, () => [triggerRef.value, menuRef.value], close);
defineExpose({ openAt, close });
</script>

<template>
  <span ref="triggerRef" class="zgy-menu-trigger" @click="toggle">
    <slot :open="open" />
  </span>
  <Teleport to="body">
    <Transition name="zgy-pop">
      <div
        v-if="open"
        ref="menuRef"
        role="menu"
        tabindex="-1"
        class="zgy-menu zgy-overlay-surface"
        v-bind="portalAttrs"
        :style="style"
        @keydown="onKeyDown"
      >
      <template v-for="(item, idx) in items" :key="item.id">
        <div v-if="item.separator" role="separator" class="zgy-menu__sep" />
        <button
          v-else
          type="button"
          :role="item.checked !== undefined ? 'menuitemcheckbox' : 'menuitem'"
          :aria-checked="item.checked !== undefined ? (item.checked ? 'true' : 'false') : undefined"
          class="zgy-menu__item"
          :class="{
            'zgy-menu__item--active': idx === activeIdx,
            'zgy-menu__item--danger': item.danger,
            'zgy-menu__item--disabled': item.disabled,
          }"
          :disabled="item.disabled"
          @pointerenter="activeIdx = idx"
          @click="pick(item)"
        >
          <span class="zgy-menu__lead">
            <ZIcon v-if="item.checked" name="check" :size="13" />
            <ZIcon v-else-if="item.icon" :name="item.icon" :size="14" />
          </span>
          <span class="zgy-menu__label">{{ item.label }}</span>
          <kbd v-if="item.shortcut" class="zgy-menu__shortcut">{{ item.shortcut }}</kbd>
          <ZIcon v-if="item.children?.length" name="chevron-right" :size="12" class="zgy-menu__sub" />
        </button>
      </template>
    </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zgy-menu-trigger {
  display: inline-flex;
}

.zgy-menu {
  position: fixed;
  z-index: var(--zgy-z-dropdown);
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: var(--zgy-sp-xs);
  border-radius: var(--zgy-r-lg);
  outline: none;
}

.zgy-menu__sep {
  height: 1px;
  margin: var(--zgy-sp-xs) var(--zgy-sp-sm);
  background: var(--zgy-hairline);
}

.zgy-menu__item {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  width: 100%;
  padding: 6px 10px;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-text);
  font-family: inherit;
  font-size: var(--zgy-fs-body);
  text-align: left;
  cursor: pointer;
}

.zgy-menu__item--active:not(:disabled) {
  background: var(--zgy-selected);
}

.zgy-menu__item--danger:not(:disabled) {
  color: var(--zgy-danger);
}

.zgy-menu__item--disabled {
  color: var(--zgy-disabled);
  cursor: not-allowed;
}

.zgy-menu__lead {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 15px;
  color: var(--zgy-muted);
  flex-shrink: 0;
}

.zgy-menu__label {
  flex: 1 1 auto;
  white-space: nowrap;
}

.zgy-menu__shortcut {
  font-family: var(--zgy-font-mono);
  font-size: 10px;
  color: var(--zgy-subtle);
}

.zgy-menu__sub {
  color: var(--zgy-subtle);
}
</style>
