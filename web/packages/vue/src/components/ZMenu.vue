<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import type { ZgyIconName } from "@zgy-ui/tokens";
import { useDismiss } from "../composables/useDismiss";
import { syncPortalElementAttrs, useOverlayZIndex, usePortalAttrs } from "../composables/useZgyTheme";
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
  trigger?: "click" | "contextmenu";
  disabled?: boolean;
}

const props = withDefaults(defineProps<ZMenuProps>(), {
  align: "start",
  trigger: "click",
  disabled: false,
});

const emit = defineEmits<{
  select: [item: ZMenuItem];
  open: [];
  close: [];
}>();

const portalAttrs = usePortalAttrs();
const overlayZ = useOverlayZIndex();
const triggerRef = ref<HTMLElement | null>(null);
const menuRef = ref<HTMLElement | null>(null);
const submenuRef = ref<HTMLElement | null>(null);
const open = ref(false);
const style = ref<Record<string, string>>({});
const activeIdx = ref(-1);
const openSubmenuIdx = ref(-1);
const submenuActiveIdx = ref(-1);
const submenuFlippedLeft = ref(false);
const submenuStyle = ref<Record<string, string>>({});

const activeSubmenuItems = () => {
  const parent = props.items[openSubmenuIdx.value];
  return parent?.children ?? [];
};

const placeAt = (x: number, y: number, width = 204) => {
  const safeX = Math.max(8, Math.min(window.innerWidth - width - 8, x));
  const estHeight = Math.min(340, props.items.length * 32 + 16);
  const safeY = Math.max(8, Math.min(window.innerHeight - estHeight - 8, y));
  style.value = { zIndex: String(overlayZ.value), left: `${safeX}px`, top: `${safeY}px`, minWidth: `${width}px` };
};

const close = () => {
  if (!open.value) return;
  open.value = false;
  activeIdx.value = -1;
  openSubmenuIdx.value = -1;
  submenuActiveIdx.value = -1;
  emit("close");
};

const positionSubmenu = (item: ZMenuItem, base: HTMLElement | null) => {
  if (!base || !item.children?.length) return false;
  const r = base.getBoundingClientRect();
  const width = 192;
  const openLeft = r.right + width > window.innerWidth - 8 && r.left > width + 8;
  submenuFlippedLeft.value = openLeft;
  const left = openLeft ? Math.max(8, r.left - width - 4) : r.right + 4;
  const estH = Math.min(300, item.children.length * 32 + 12);
  const top = Math.max(8, Math.min(window.innerHeight - estH - 8, r.top - 4));
  submenuStyle.value = { zIndex: String(overlayZ.value + 2), left: `${left}px`, top: `${top}px`, minWidth: `${width}px` };
  return true;
};

const openSubmenuFor = (idx: number, rowEl?: HTMLElement | null) => {
  const item = props.items[idx];
  if (!item?.children?.length || item.disabled) {
    openSubmenuIdx.value = -1;
    submenuActiveIdx.value = -1;
    return;
  }
  // Compute position synchronously when the row element is available so the
  // enter transition frame starts at the final screen coordinates.
  const immediateBase =
    rowEl ?? (menuRef.value?.querySelector(`[data-menu-idx="${idx}"]`) as HTMLElement | null);
  const positioned = positionSubmenu(item, immediateBase);
  openSubmenuIdx.value = idx;
  submenuActiveIdx.value = item.children.findIndex((c) => !c.separator && !c.disabled);
  if (!positioned) {
    nextTick(() => {
      const base =
        menuRef.value?.querySelector(`[data-menu-idx="${idx}"]`) as HTMLElement | null;
      positionSubmenu(item, base);
    });
  }
};

const openFromTrigger = () => {
  if (props.disabled) return;
  const el = triggerRef.value;
  if (!el) return;
  const r = el.getBoundingClientRect();
  const x = props.align === "end" ? r.right - 204 : r.left;
  placeAt(x, r.bottom + 4, 204);
  open.value = true;
  openSubmenuIdx.value = -1;
  emit("open");
  nextTick(() => {
    placeAt(x, r.bottom + 4, 204);
    activeIdx.value = props.items.findIndex((i) => !i.separator && !i.disabled);
    menuRef.value?.focus();
  });
};

const openAt = (x: number, y: number) => {
  if (props.disabled) return;
  placeAt(x, y, 204);
  open.value = true;
  openSubmenuIdx.value = -1;
  emit("open");
  nextTick(() => {
    placeAt(x, y, 204);
    activeIdx.value = props.items.findIndex((i) => !i.separator && !i.disabled);
    menuRef.value?.focus();
  });
};

const onTriggerClick = () => {
  if (props.disabled || props.trigger !== "click") return;
  if (open.value) close();
  else openFromTrigger();
};

const onTriggerContextMenu = (e: MouseEvent) => {
  if (props.disabled || props.trigger !== "contextmenu") return;
  e.preventDefault();
  openAt(e.clientX, e.clientY);
};

const pick = (item: ZMenuItem, idx?: number) => {
  if (item.disabled || item.separator) return;
  if (item.children?.length && idx !== undefined) {
    openSubmenuFor(idx);
    return;
  }
  emit("select", item);
  close();
};

watch(
  () => props.disabled,
  (isDisabled) => {
    if (isDisabled) close();
  },
);

const onItemHover = (idx: number, e: PointerEvent) => {
  activeIdx.value = idx;
  const item = props.items[idx];
  if (item?.children?.length && !item.disabled) {
    openSubmenuFor(idx, e.currentTarget as HTMLElement | null);
  } else {
    openSubmenuIdx.value = -1;
    submenuActiveIdx.value = -1;
  }
};

const onKeyDown = (e: KeyboardEvent) => {
  // Handle navigation inside active submenu first.
  if (openSubmenuIdx.value >= 0) {
    const subItems = activeSubmenuItems();
    const validSub = subItems
      .map((item, i) => ({ item, i }))
      .filter(({ item }) => !item.separator && !item.disabled);
    if (e.key === "ArrowLeft" || e.key === "Escape") {
      e.preventDefault();
      openSubmenuIdx.value = -1;
      submenuActiveIdx.value = -1;
      return;
    }
    if (validSub.length > 0) {
      const pos = validSub.findIndex(({ i }) => i === submenuActiveIdx.value);
      if (e.key === "ArrowDown") {
        e.preventDefault();
        submenuActiveIdx.value = validSub[(pos + 1) % validSub.length].i;
        return;
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        submenuActiveIdx.value = validSub[(pos - 1 + validSub.length) % validSub.length].i;
        return;
      }
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        const leaf = subItems[submenuActiveIdx.value];
        if (leaf) pick(leaf);
        return;
      }
    }
  }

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
  } else if (e.key === "ArrowRight") {
    const item = props.items[activeIdx.value];
    if (item?.children?.length && !item.disabled) {
      e.preventDefault();
      openSubmenuFor(activeIdx.value);
    }
  } else if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    const target = props.items[activeIdx.value];
    if (target) pick(target, activeIdx.value);
  } else if (e.key === "Escape") {
    e.preventDefault();
    close();
  }
};

useDismiss(open, () => [triggerRef.value, menuRef.value, submenuRef.value], close);
defineExpose({ openAt, close });
</script>

<template>
  <span
    ref="triggerRef"
    class="zgy-menu-trigger"
    @click="onTriggerClick"
    @contextmenu="onTriggerContextMenu"
  >
    <slot :open="open" />
  </span>
  <Teleport to="body">
    <Transition name="zgy-pop" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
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
            :data-menu-idx="idx"
            type="button"
            :role="item.checked !== undefined ? 'menuitemcheckbox' : 'menuitem'"
            :aria-checked="item.checked !== undefined ? (item.checked ? 'true' : 'false') : undefined"
            :aria-haspopup="item.children?.length ? 'menu' : undefined"
            :aria-expanded="item.children?.length ? (openSubmenuIdx === idx ? 'true' : 'false') : undefined"
            class="zgy-menu__item"
            :class="{
              'zgy-menu__item--active': idx === activeIdx,
              'zgy-menu__item--danger': item.danger,
              'zgy-menu__item--disabled': item.disabled,
            }"
            :disabled="item.disabled"
            @pointerenter="onItemHover(idx, $event)"
            @click="pick(item, idx)"
          >
            <span class="zgy-menu__lead">
              <ZIcon v-if="item.checked" name="check" :size="13" />
              <ZIcon v-else-if="item.icon" :name="item.icon" :size="14" />
            </span>
            <span class="zgy-menu__label">{{ item.label }}</span>
            <kbd v-if="item.shortcut" class="zgy-menu__shortcut">{{ item.shortcut }}</kbd>
            <ZIcon
              v-if="item.children?.length"
              :name="openSubmenuIdx === idx && submenuFlippedLeft ? 'chevron-left' : 'chevron-right'"
              :size="12"
              class="zgy-menu__sub"
            />
          </button>
        </template>
      </div>
    </Transition>
    <Transition name="zgy-pop" @before-leave="(el) => syncPortalElementAttrs(el, portalAttrs)">
      <div
        v-if="open && openSubmenuIdx >= 0 && activeSubmenuItems().length > 0"
        ref="submenuRef"
        role="menu"
        class="zgy-menu zgy-menu--sub zgy-overlay-surface"
        v-bind="portalAttrs"
        :style="submenuStyle"
        @keydown="onKeyDown"
      >
        <template v-for="(sub, sIdx) in activeSubmenuItems()" :key="sub.id">
          <div v-if="sub.separator" role="separator" class="zgy-menu__sep" />
          <button
            v-else
            type="button"
            :role="sub.checked !== undefined ? 'menuitemcheckbox' : 'menuitem'"
            :aria-checked="sub.checked !== undefined ? (sub.checked ? 'true' : 'false') : undefined"
            class="zgy-menu__item"
            :class="{
              'zgy-menu__item--active': sIdx === submenuActiveIdx,
              'zgy-menu__item--danger': sub.danger,
              'zgy-menu__item--disabled': sub.disabled,
            }"
            :disabled="sub.disabled"
            @pointerenter="submenuActiveIdx = sIdx"
            @click="pick(sub)"
          >
            <span class="zgy-menu__lead">
              <ZIcon v-if="sub.checked" name="check" :size="13" />
              <ZIcon v-else-if="sub.icon" :name="sub.icon" :size="14" />
            </span>
            <span class="zgy-menu__label">{{ sub.label }}</span>
            <kbd v-if="sub.shortcut" class="zgy-menu__shortcut">{{ sub.shortcut }}</kbd>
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

.zgy-menu--sub {
  z-index: calc(var(--zgy-z-dropdown) + 2);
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
