<script setup lang="ts">
import type { ZgyIconName } from "@zgy-ui/tokens";
import ZButton from "./ZButton.vue";
import ZIcon from "./ZIcon.vue";

export interface ZEmptyStateProps {
  title: string;
  description?: string;
  icon?: ZgyIconName;
  actionLabel?: string;
}

withDefaults(defineProps<ZEmptyStateProps>(), {
  description: undefined,
  icon: "layers",
  actionLabel: undefined,
});

const emit = defineEmits<{
  action: [];
}>();
</script>

<template>
  <div class="zgy-empty">
    <div class="zgy-empty__icon" aria-hidden="true">
      <ZIcon :name="icon" :size="20" />
    </div>
    <h3 class="zgy-empty__title">{{ title }}</h3>
    <p v-if="description" class="zgy-empty__desc">{{ description }}</p>
    <div v-if="actionLabel || $slots.action" class="zgy-empty__action">
      <slot name="action">
        <ZButton variant="primary" size="sm" @click="emit('action')">
          {{ actionLabel }}
        </ZButton>
      </slot>
    </div>
  </div>
</template>

<style scoped>
.zgy-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: var(--zgy-sp-sm);
  padding: var(--zgy-sp-xxxxl) var(--zgy-sp-xxl);
  border-radius: var(--zgy-r-panel);
  background: var(--zgy-control-bg);
  border: 1px dashed var(--zgy-soft-border);
}

.zgy-empty__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--zgy-surface);
  border: 1px solid var(--zgy-soft-border);
  color: var(--zgy-muted);
  margin-bottom: 2px;
}

.zgy-empty__title {
  margin: 0;
  font-size: var(--zgy-fs-section);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
}

.zgy-empty__desc {
  margin: 0;
  max-width: 320px;
  font-size: var(--zgy-fs-small);
  color: var(--zgy-muted);
  line-height: 1.5;
}

.zgy-empty__action {
  margin-top: var(--zgy-sp-sm);
}
</style>
