<script setup lang="ts">
import { computed, toRef } from "vue";
import type { ZgyQualityTier, ZgyThemeInput } from "@zgy-ui/tokens";
import { createZgyThemeContext } from "../composables/useZgyTheme";
import { useReducedMotion } from "../composables/useReducedMotion";

export interface ZThemeProviderProps {
  theme?: ZgyThemeInput;
  quality?: ZgyQualityTier;
  reducedMotion?: boolean;
  ambient?: boolean;
  tag?: string;
}

const props = withDefaults(defineProps<ZThemeProviderProps>(), {
  theme: "liquid-dark",
  quality: "full",
  reducedMotion: false,
  ambient: false,
  tag: "div",
});

const systemReduced = useReducedMotion();
const themeRef = toRef(props, "theme");
const qualityRef = toRef(props, "quality");
const reducedRef = toRef(props, "reducedMotion");

const ctx = createZgyThemeContext(
  themeRef as unknown as import("vue").Ref<ZgyThemeInput>,
  qualityRef as unknown as import("vue").Ref<ZgyQualityTier>,
  reducedRef as unknown as import("vue").Ref<boolean>,
  systemReduced,
);

const rootClasses = computed(() => [
  "zgy-root",
  { "zgy-root--ambient": props.ambient },
]);
</script>

<template>
  <component
    :is="tag"
    :class="rootClasses"
    :data-zgy-theme="ctx.theme.value"
    :data-zgy-quality="ctx.quality.value"
    :data-zgy-motion="ctx.effectiveMotionReduced.value ? 'reduced' : 'full'"
  >
    <slot />
  </component>
</template>
