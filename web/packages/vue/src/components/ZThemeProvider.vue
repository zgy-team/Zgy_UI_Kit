<script lang="ts">
import { ref } from "vue";

// Reactive stack ensures ownership hands off automatically if the active provider unmounts or switches theme.
let nextProviderId = 1;
const activeDefProviders = ref<number[]>([]);
</script>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, watch } from "vue";
import { QUALITY_TIERS, THEME_IDS, normalizeThemeId, type ZgyQualityTier, type ZgyThemeId, type ZgyThemeInput } from "@zgy-ui/tokens";
import { createZgyThemeContext, isLiquidTheme } from "../composables/useZgyTheme";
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
  followSystem?: boolean;
  storageKey?: string;
  ambient?: boolean;
  tag?: string;
}

const props = withDefaults(defineProps<ZThemeProviderProps>(), {
  theme: "liquid-dark",
  quality: "full",
  reducedMotion: false,
  followSystem: false,
  storageKey: undefined,
  ambient: false,
  tag: "div",
});

const emit = defineEmits<{
  "update:theme": [value: ZgyThemeInput];
  "update:quality": [value: ZgyQualityTier];
  "update:reducedMotion": [value: boolean];
}>();

const instanceId = nextProviderId++;
const systemReduced = useReducedMotion();

// Local writable refs keep useZgyTheme() setters working even when props are not v-model bound.
const localTheme = ref<ZgyThemeInput>(props.theme);
const localQuality = ref<ZgyQualityTier>(props.quality);
const localReduced = ref<boolean>(props.reducedMotion);

watch(() => props.theme, (val) => { localTheme.value = val; });
watch(() => props.quality, (val) => { localQuality.value = val; });
watch(() => props.reducedMotion, (val) => { localReduced.value = val; });

watch(localTheme, (val) => {
  if (val !== props.theme) emit("update:theme", val);
});
watch(localQuality, (val) => {
  if (val !== props.quality) emit("update:quality", val);
});
watch(localReduced, (val) => {
  if (val !== props.reducedMotion) emit("update:reducedMotion", val);
});

const ctx = createZgyThemeContext(
  localTheme,
  localQuality,
  localReduced,
  systemReduced,
);

// Opt-in system light/dark tracking (preserves liquid vs flat family).
let colorSchemeMql: MediaQueryList | null = null;
const applySystemScheme = (isLight: boolean) => {
  if (!props.followSystem) return;
  const current = ctx.theme.value;
  if (isLiquidTheme(current)) {
    localTheme.value = isLight ? "liquid-light" : "liquid-dark";
  } else {
    localTheme.value = isLight ? "daiqing-light" : "daiqing-dark";
  }
};
const onColorSchemeChange = (e: MediaQueryListEvent) => applySystemScheme(e.matches);

watch(
  () => props.followSystem,
  (enabled) => {
    if (enabled && colorSchemeMql) {
      applySystemScheme(colorSchemeMql.matches);
    }
  },
);

const readPersistedState = (): { theme?: ZgyThemeId; quality?: ZgyQualityTier } | null => {
  if (!props.storageKey || typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(props.storageKey);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { theme?: unknown; quality?: unknown };
    const result: { theme?: ZgyThemeId; quality?: ZgyQualityTier } = {};
    if (typeof parsed.theme === "string") {
      const normalized = normalizeThemeId(parsed.theme);
      if ((THEME_IDS as readonly string[]).includes(normalized)) {
        result.theme = normalized;
      }
    }
    if (typeof parsed.quality === "string" && (QUALITY_TIERS as readonly string[]).includes(parsed.quality)) {
      result.quality = parsed.quality as ZgyQualityTier;
    }
    return result;
  } catch {
    return null;
  }
};

const writePersistedState = () => {
  if (!props.storageKey || typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      props.storageKey,
      JSON.stringify({ theme: ctx.theme.value, quality: localQuality.value }),
    );
  } catch {
    // Ignore storage quota or private-mode restrictions.
  }
};

watch([() => ctx.theme.value, localQuality], () => {
  if (props.storageKey) writePersistedState();
});

onMounted(() => {
  const persisted = readPersistedState();
  if (persisted?.theme) localTheme.value = persisted.theme;
  if (persisted?.quality) localQuality.value = persisted.quality;
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
  colorSchemeMql = window.matchMedia("(prefers-color-scheme: light)");
  if (props.followSystem && !persisted?.theme) applySystemScheme(colorSchemeMql.matches);
  colorSchemeMql.addEventListener?.("change", onColorSchemeChange);
});

// Short-lived transition flag avoids permanent repaint cost while smoothing theme swaps.
const switching = ref(false);
let switchTimer: ReturnType<typeof setTimeout> | null = null;
watch(
  () => ctx.theme.value,
  (next, prev) => {
    if (!prev || next === prev || ctx.effectiveMotionReduced.value) return;
    switching.value = true;
    if (switchTimer) clearTimeout(switchTimer);
    switchTimer = setTimeout(() => {
      switching.value = false;
      switchTimer = null;
    }, 180);
  },
);

const shouldOwnDefs = computed(() => ctx.refractActive.value);

const addOwner = () => {
  if (!activeDefProviders.value.includes(instanceId)) {
    activeDefProviders.value = [...activeDefProviders.value, instanceId];
  }
};

const removeOwner = () => {
  if (activeDefProviders.value.includes(instanceId)) {
    activeDefProviders.value = activeDefProviders.value.filter((id) => id !== instanceId);
  }
};

watch(
  shouldOwnDefs,
  (active) => {
    if (active) addOwner();
    else removeOwner();
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  removeOwner();
  colorSchemeMql?.removeEventListener?.("change", onColorSchemeChange);
  colorSchemeMql = null;
  if (switchTimer) {
    clearTimeout(switchTimer);
    switchTimer = null;
  }
});

const ownsSharedDefs = computed(
  () => ctx.refractActive.value && activeDefProviders.value[0] === instanceId,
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
    :data-zgy-switching="switching ? 'true' : undefined"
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
