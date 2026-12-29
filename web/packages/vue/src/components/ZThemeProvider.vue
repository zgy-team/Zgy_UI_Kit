<script lang="ts">
import { ref } from "vue";

// Module-level owner guard ensures nested/multiple ZThemeProviders never emit duplicate SVG filter IDs.
let sharedDefsOwner = 0;
let nextProviderId = 1;
const activeDefsOwner = ref(0);
</script>

<script setup lang="ts">
import { computed, onBeforeUnmount, toRef, watch } from "vue";
import type { ZgyQualityTier, ZgyThemeInput } from "@zgy-ui/tokens";
import { createZgyThemeContext } from "../composables/useZgyTheme";
import { useReducedMotion } from "../composables/useReducedMotion";
import {
  SHARED_PILL_FILTER_ID,
  SHARED_SURFACE_FILTER_ID,
  generateLiquidDisplacementMap,
} from "../utils/liquidDisplacement";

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

const instanceId = nextProviderId++;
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

const shouldOwnDefs = computed(() => ctx.refractActive.value);

watch(
  shouldOwnDefs,
  (active) => {
    if (active && sharedDefsOwner === 0) {
      sharedDefsOwner = instanceId;
      activeDefsOwner.value = instanceId;
    } else if (!active && sharedDefsOwner === instanceId) {
      sharedDefsOwner = 0;
      activeDefsOwner.value = 0;
    }
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  if (sharedDefsOwner === instanceId) {
    sharedDefsOwner = 0;
    activeDefsOwner.value = 0;
  }
});

const ownsSharedDefs = computed(
  () => ctx.refractActive.value && activeDefsOwner.value === instanceId,
);

const surfaceMapUrl = computed(() =>
  ownsSharedDefs.value ? generateLiquidDisplacementMap(256, 160, "standard", 16) : "",
);

const pillMapUrl = computed(() =>
  ownsSharedDefs.value ? generateLiquidDisplacementMap(192, 64, "shader", 24) : "",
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
    :data-zgy-refract="ctx.refractActive.value ? 'on' : 'off'"
  >
    <svg
      v-if="ownsSharedDefs && surfaceMapUrl && pillMapUrl"
      class="zgy-liquid-shared-defs"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <filter
          :id="SHARED_SURFACE_FILTER_ID"
          x="-25%"
          y="-25%"
          width="150%"
          height="150%"
          color-interpolation-filters="sRGB"
        >
          <feImage
            :href="surfaceMapUrl"
            x="0"
            y="0"
            width="100%"
            height="100%"
            preserveAspectRatio="none"
            result="MAP"
          />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="26" xChannelSelector="R" yChannelSelector="B" result="RD" />
          <feColorMatrix in="RD" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="RC" />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="24.4" xChannelSelector="R" yChannelSelector="B" result="GD" />
          <feColorMatrix in="GD" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="GC" />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="22.8" xChannelSelector="R" yChannelSelector="B" result="BD" />
          <feColorMatrix in="BD" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="BC" />
          <feBlend in="GC" in2="BC" mode="screen" result="GB" />
          <feBlend in="RC" in2="GB" mode="screen" result="RGB" />
          <feGaussianBlur in="RGB" stdDeviation="0.22" />
        </filter>

        <filter
          :id="SHARED_PILL_FILTER_ID"
          x="-30%"
          y="-30%"
          width="160%"
          height="160%"
          color-interpolation-filters="sRGB"
        >
          <feImage
            :href="pillMapUrl"
            x="0"
            y="0"
            width="100%"
            height="100%"
            preserveAspectRatio="none"
            result="MAP"
          />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="34" xChannelSelector="R" yChannelSelector="B" result="RD" />
          <feColorMatrix in="RD" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="RC" />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="31.6" xChannelSelector="R" yChannelSelector="B" result="GD" />
          <feColorMatrix in="GD" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="GC" />
          <feDisplacementMap in="SourceGraphic" in2="MAP" scale="29.2" xChannelSelector="R" yChannelSelector="B" result="BD" />
          <feColorMatrix in="BD" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="BC" />
          <feBlend in="GC" in2="BC" mode="screen" result="GB" />
          <feBlend in="RC" in2="GB" mode="screen" result="RGB" />
          <feGaussianBlur in="RGB" stdDeviation="0.22" />
        </filter>
      </defs>
    </svg>
    <slot />
  </component>
</template>

<style scoped>
.zgy-liquid-shared-defs {
  position: absolute;
  width: 0;
  height: 0;
  overflow: hidden;
  pointer-events: none;
}
</style>
