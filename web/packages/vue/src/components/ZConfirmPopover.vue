<script setup lang="ts">
import ZButton from "./ZButton.vue";
import ZPopover from "./ZPopover.vue";

export interface ZConfirmPopoverProps {
  title?: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: "default" | "danger";
  placement?: "top" | "bottom" | "left" | "right";
  width?: number | string;
  disabled?: boolean;
}

withDefaults(defineProps<ZConfirmPopoverProps>(), {
  title: "Are you sure?",
  description: undefined,
  confirmLabel: "Confirm",
  cancelLabel: "Cancel",
  tone: "default",
  placement: "top",
  width: 248,
  disabled: false,
});

const emit = defineEmits<{
  confirm: [];
  cancel: [];
}>();

const onConfirm = (close: () => void) => {
  emit("confirm");
  close();
};

const onCancel = (close: () => void) => {
  emit("cancel");
  close();
};
</script>

<template>
  <ZPopover :title="title" :placement="placement" :width="width" :disabled="disabled">
    <slot />
    <template #content="{ close }">
      <div class="zgy-confirm">
        <p v-if="description" class="zgy-confirm__desc">{{ description }}</p>
        <div class="zgy-confirm__actions">
          <ZButton size="sm" variant="ghost" @click="onCancel(close)">
            {{ cancelLabel }}
          </ZButton>
          <ZButton
            size="sm"
            :variant="tone === 'danger' ? 'danger' : 'primary'"
            @click="onConfirm(close)"
          >
            {{ confirmLabel }}
          </ZButton>
        </div>
      </div>
    </template>
  </ZPopover>
</template>

<style scoped>
.zgy-confirm {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.zgy-confirm__desc {
  margin: 0;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  line-height: 1.45;
}

.zgy-confirm__actions {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
}
</style>
