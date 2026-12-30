<script setup lang="ts">
import { computed } from "vue";
import ZIcon from "./ZIcon.vue";

export interface ZTitleBarProps {
  title?: string;
  subtitle?: string;
  height?: number;
  draggable?: boolean;
  showMinimize?: boolean;
  showMaximize?: boolean;
  showClose?: boolean;
  maximized?: boolean;
  platform?: "windows" | "macos";
}

const props = withDefaults(defineProps<ZTitleBarProps>(), {
  title: undefined,
  subtitle: undefined,
  height: 38,
  draggable: true,
  showMinimize: true,
  showMaximize: true,
  showClose: true,
  maximized: false,
  platform: "windows",
});

const emit = defineEmits<{
  minimize: [];
  maximize: [];
  close: [];
}>();

const dragAttr = computed(() => (props.draggable ? "" : undefined));
const hasControls = computed(() => props.showMinimize || props.showMaximize || props.showClose);
</script>

<template>
  <header
    class="zgy-titlebar zgy-surface"
    :class="`zgy-titlebar--${platform}`"
    :style="{ height: `${height}px` }"
    :data-tauri-drag-region="dragAttr"
  >
    <div v-if="platform === 'macos' && hasControls" class="zgy-titlebar__lights">
      <button
        v-if="showClose"
        type="button"
        class="zgy-titlebar__light zgy-titlebar__light--close"
        aria-label="Close"
        @click="emit('close')"
      />
      <button
        v-if="showMinimize"
        type="button"
        class="zgy-titlebar__light zgy-titlebar__light--min"
        aria-label="Minimize"
        @click="emit('minimize')"
      />
      <button
        v-if="showMaximize"
        type="button"
        class="zgy-titlebar__light zgy-titlebar__light--max"
        :aria-label="maximized ? 'Restore' : 'Maximize'"
        @click="emit('maximize')"
      />
    </div>

    <div class="zgy-titlebar__leading" :data-tauri-drag-region="dragAttr">
      <slot name="leading">
        <span v-if="title" class="zgy-titlebar__title" :data-tauri-drag-region="dragAttr">{{ title }}</span>
        <span v-if="subtitle" class="zgy-titlebar__subtitle" :data-tauri-drag-region="dragAttr">{{ subtitle }}</span>
      </slot>
    </div>

    <div class="zgy-titlebar__center" :data-tauri-drag-region="dragAttr">
      <slot name="center" />
    </div>

    <div class="zgy-titlebar__trailing">
      <slot name="trailing" />
    </div>

    <div v-if="platform === 'windows' && hasControls" class="zgy-titlebar__controls">
      <button
        v-if="showMinimize"
        type="button"
        class="zgy-titlebar__btn"
        aria-label="Minimize"
        @click="emit('minimize')"
      >
        <ZIcon name="minus" :size="13" />
      </button>
      <button
        v-if="showMaximize"
        type="button"
        class="zgy-titlebar__btn"
        :aria-label="maximized ? 'Restore' : 'Maximize'"
        @click="emit('maximize')"
      >
        <svg
          v-if="!maximized"
          width="11"
          height="11"
          viewBox="0 0 12 12"
          fill="none"
          stroke="currentColor"
          stroke-width="1.2"
          aria-hidden="true"
        >
          <rect x="2" y="2" width="8" height="8" rx="1" />
        </svg>
        <svg
          v-else
          width="11"
          height="11"
          viewBox="0 0 12 12"
          fill="none"
          stroke="currentColor"
          stroke-width="1.2"
          aria-hidden="true"
        >
          <rect x="2" y="3.5" width="6.5" height="6.5" rx="1" />
          <path d="M4 3.5V2.5a1 1 0 0 1 1-1h4.5a1 1 0 0 1 1 1V7a1 1 0 0 1-1 1H8.5" />
        </svg>
      </button>
      <button
        v-if="showClose"
        type="button"
        class="zgy-titlebar__btn zgy-titlebar__btn--close"
        aria-label="Close"
        @click="emit('close')"
      >
        <ZIcon name="close" :size="13" />
      </button>
    </div>
  </header>
</template>

<style scoped>
.zgy-titlebar {
  display: flex;
  align-items: center;
  gap: var(--zgy-sp-md);
  width: 100%;
  padding: 0 6px 0 12px;
  border-radius: var(--zgy-r-panel);
  user-select: none;
  min-width: 0;
}

.zgy-titlebar__leading {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-sm);
  min-width: 0;
  flex-shrink: 1;
}

.zgy-titlebar__title {
  font-size: var(--zgy-fs-small);
  font-weight: var(--zgy-fw-section);
  color: var(--zgy-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.zgy-titlebar__subtitle {
  font-size: var(--zgy-fs-caption);
  color: var(--zgy-subtle);
  white-space: nowrap;
}

.zgy-titlebar__center {
  flex: 1 1 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
}

.zgy-titlebar__trailing {
  display: inline-flex;
  align-items: center;
  gap: var(--zgy-sp-xs);
  flex-shrink: 0;
}

.zgy-titlebar__controls {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}

.zgy-titlebar__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 26px;
  padding: 0;
  border: 0;
  border-radius: var(--zgy-r-sm);
  background: transparent;
  color: var(--zgy-muted);
  cursor: pointer;
  transition:
    background-color var(--zgy-dur-hover) var(--zgy-ease-standard),
    color var(--zgy-dur-hover) var(--zgy-ease-standard);
}

.zgy-titlebar__btn:hover {
  background: var(--zgy-control-hover);
  color: var(--zgy-text);
}

.zgy-titlebar__btn--close:hover {
  background: rgba(212, 68, 86, 0.86);
  color: #ffffff;
}

.zgy-titlebar__lights {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding-right: 4px;
  flex-shrink: 0;
}

.zgy-titlebar__light {
  width: 12px;
  height: 12px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid rgba(0, 0, 0, 0.16);
  cursor: pointer;
}

.zgy-titlebar__light--close {
  background: #ff5f57;
}

.zgy-titlebar__light--min {
  background: #febc2e;
}

.zgy-titlebar__light--max {
  background: #28c840;
}
</style>
