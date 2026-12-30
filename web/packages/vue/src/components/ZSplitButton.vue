<script setup lang="ts">
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZButton, { type ZButtonSize, type ZButtonVariant } from "./ZButton.vue";
import ZIcon from "./ZIcon.vue";
import ZMenu, { type ZMenuItem } from "./ZMenu.vue";

export interface ZSplitButtonProps {
  label: string;
  icon?: ZgyIconName;
  items: ZMenuItem[];
  variant?: ZButtonVariant;
  size?: ZButtonSize;
  disabled?: boolean;
  loading?: boolean;
  menuAriaLabel?: string;
}

withDefaults(defineProps<ZSplitButtonProps>(), {
  icon: undefined,
  variant: "primary",
  size: "md",
  disabled: false,
  loading: false,
  menuAriaLabel: "More actions",
});

const emit = defineEmits<{
  click: [event: MouseEvent];
  select: [item: ZMenuItem];
}>();
</script>

<template>
  <div
    class="zgy-splitbtn"
    :class="{ 'zgy-splitbtn--disabled': disabled }"
    role="group"
    :aria-label="label"
  >
    <ZButton
      class="zgy-splitbtn__main"
      :variant="variant"
      :size="size"
      :icon="icon"
      :disabled="disabled"
      :loading="loading"
      @click="emit('click', $event)"
    >
      {{ label }}
    </ZButton>
    <ZMenu :items="items" :disabled="disabled || loading" @select="emit('select', $event)">
      <ZButton
        class="zgy-splitbtn__caret"
        :variant="variant"
        :size="size"
        :disabled="disabled || loading"
        :aria-label="menuAriaLabel"
      >
        <ZIcon name="chevron-down" :size="12" />
      </ZButton>
    </ZMenu>
  </div>
</template>

<style scoped>
.zgy-splitbtn {
  display: inline-flex;
  align-items: stretch;
  gap: 1px;
}

.zgy-splitbtn :deep(.zgy-splitbtn__main) {
  border-top-right-radius: 4px !important;
  border-bottom-right-radius: 4px !important;
}

.zgy-splitbtn :deep(.zgy-splitbtn__caret) {
  border-top-left-radius: 4px !important;
  border-bottom-left-radius: 4px !important;
  padding-left: 7px;
  padding-right: 8px;
}

.zgy-splitbtn--disabled {
  opacity: 0.7;
}
</style>
