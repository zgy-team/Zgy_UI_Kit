<script setup lang="ts">
import { ref } from "vue";
import ZMenu, { type ZMenuItem } from "./ZMenu.vue";

export interface ZContextMenuProps {
  items: ZMenuItem[];
  disabled?: boolean;
  tag?: string;
}

const props = withDefaults(defineProps<ZContextMenuProps>(), {
  disabled: false,
  tag: "div",
});

const emit = defineEmits<{
  select: [item: ZMenuItem];
  open: [];
  close: [];
}>();

const hostRef = ref<HTMLElement | null>(null);
const menuRef = ref<InstanceType<typeof ZMenu> | null>(null);

const openAt = (x: number, y: number) => {
  if (props.disabled) return;
  menuRef.value?.openAt(x, y);
};

const close = () => {
  menuRef.value?.close();
};

const onContextMenu = (e: MouseEvent) => {
  if (props.disabled) return;
  e.preventDefault();
  e.stopPropagation();
  openAt(e.clientX, e.clientY);
};

const onKeyDown = (e: KeyboardEvent) => {
  if (props.disabled) return;
  if (e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) {
    e.preventDefault();
    const r = hostRef.value?.getBoundingClientRect();
    openAt(r ? r.left + 16 : 24, r ? r.top + 16 : 24);
  }
};

defineExpose({ openAt, close });
</script>

<template>
  <component
    :is="tag"
    ref="hostRef"
    class="zgy-context-target"
    @contextmenu="onContextMenu"
    @keydown="onKeyDown"
  >
    <slot />
    <ZMenu
      ref="menuRef"
      :items="items"
      :disabled="disabled"
      trigger="contextmenu"
      @select="(item) => emit('select', item)"
      @open="emit('open')"
      @close="emit('close')"
    />
  </component>
</template>

<style scoped>
.zgy-context-target {
  min-width: 0;
}
</style>
