<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from "vue";
import { useSpring } from "../composables/useSpring";
import { isLiquidTheme, useZgyTheme } from "../composables/useZgyTheme";
import {
  generateLiquidDisplacementMap,
  supportsSvgBackdropRefraction,
  type ZLiquidGlassMode,
} from "../utils/liquidDisplacement";

export type { ZLiquidGlassMode };

export interface ZLiquidGlassProps {
  mode?: ZLiquidGlassMode;
  displacementScale?: number;
  blurAmount?: number;
  saturation?: number;
  aberrationIntensity?: number;
  elasticity?: number;
  cornerRadius?: number;
  interactive?: boolean;
  overLight?: boolean;
  tag?: string;
}

const props = withDefaults(defineProps<ZLiquidGlassProps>(), {
  mode: "shader",
  displacementScale: 52,
  blurAmount: 10,
  saturation: 170,
  aberrationIntensity: 1.6,
  elasticity: 0.14,
  cornerRadius: 16,
  interactive: false,
  overLight: false,
  tag: "div",
});

const ctx = useZgyTheme();
const rootRef = ref<HTMLElement | null>(null);
const filterId = `zgy-lg-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;

const size = ref({ width: 240, height: 120 });
const mapUrl = ref("");
const isHovered = ref(false);
const isPressed = ref(false);

const canRefract = supportsSvgBackdropRefraction();

const isLiquidActive = computed(
  () => isLiquidTheme(ctx.theme.value) && ctx.quality.value !== "minimal",
);
const isLight = computed(() => ctx.theme.value === "liquid-light");
// Daylight liquid-light uses native CSS backdrop-filter without SVG feDisplacementMap
// because Chromium composites displaced backdrop layers against the dark fallback canvas into grey.
const isRefractionActive = computed(
  () => isLiquidActive.value && !isLight.value && ctx.quality.value === "full" && canRefract,
);
const isElasticActive = computed(
  () => isLiquidActive.value && props.elasticity > 0 && !ctx.effectiveMotionReduced.value,
);

const springCfg = { stiffness: 340, damping: 24, mass: 1, precision: 0.002 };
const tx = useSpring(0, springCfg);
const ty = useSpring(0, springCfg);
const sx = useSpring(1, springCfg);
const sy = useSpring(1, springCfg);

const updateMap = () => {
  if (!isRefractionActive.value) return;
  mapUrl.value = generateLiquidDisplacementMap(
    size.value.width,
    size.value.height,
    props.mode,
    props.cornerRadius,
  );
};

let lastBucketKey = "";
let ro: ResizeObserver | null = null;

const syncSizeFromEl = (width: number, height: number) => {
  if (width <= 0 || height <= 0) return;
  const qw = Math.round(width / 32) * 32;
  const qh = Math.round(height / 32) * 32;
  const key = `${qw}x${qh}`;
  if (key === lastBucketKey) return;
  lastBucketKey = key;
  size.value = { width, height };
  updateMap();
};

onMounted(() => {
  const el = rootRef.value;
  if (el) {
    const r = el.getBoundingClientRect();
    syncSizeFromEl(r.width || 240, r.height || 120);
  }
  updateMap();
  if (typeof ResizeObserver !== "undefined" && el) {
    ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        syncSizeFromEl(entry.contentRect.width, entry.contentRect.height);
      }
    });
    ro.observe(el);
  }
});

onBeforeUnmount(() => {
  ro?.disconnect();
  ro = null;
});

watch(
  () => [props.mode, props.cornerRadius, isRefractionActive.value],
  () => {
    lastBucketKey = "";
    updateMap();
  },
);

watch(isElasticActive, (active) => {
  if (!active) {
    tx.jump(0);
    ty.jump(0);
    sx.jump(1);
    sy.jump(1);
  }
});

const clamp = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v));

const onPointerMove = (e: PointerEvent) => {
  const el = rootRef.value;
  if (!el || !isLiquidActive.value) return;
  const r = el.getBoundingClientRect();
  if (r.width <= 0 || r.height <= 0) return;

  const px = clamp(((e.clientX - r.left) / r.width) * 100, 0, 100);
  const py = clamp(((e.clientY - r.top) / r.height) * 100, 0, 100);
  const mx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
  const my = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);

  // Update dynamic bevel rim & specular CSS variables directly without triggering Vue re-renders.
  el.style.setProperty("--zgy-lg-px", `${px.toFixed(1)}%`);
  el.style.setProperty("--zgy-lg-py", `${py.toFixed(1)}%`);
  el.style.setProperty("--zgy-lg-rim-angle", `${(135 + mx * 42).toFixed(1)}deg`);
  el.style.setProperty("--zgy-lg-rim-s1", `${clamp(33 + my * 14, 10, 52).toFixed(1)}%`);
  el.style.setProperty("--zgy-lg-rim-s2", `${clamp(66 + my * 16, 48, 92).toFixed(1)}%`);
  el.style.setProperty("--zgy-lg-rim-alpha", (0.42 + Math.abs(mx) * 0.24).toFixed(2));

  if (isElasticActive.value) {
    const k = clamp(props.elasticity, 0, 0.4);
    const pullX = clamp(mx * k * 28, -10, 10);
    const pullY = clamp(my * k * 24, -10, 10);
    const dist = Math.min(1, Math.sqrt(mx * mx + my * my));
    const stretch = dist * k * 0.22;
    const targetSx = props.interactive && isPressed.value ? 0.965 : clamp(1 + Math.abs(mx) * stretch - Math.abs(my) * stretch * 0.45, 0.95, 1.06);
    const targetSy = props.interactive && isPressed.value ? 0.965 : clamp(1 + Math.abs(my) * stretch - Math.abs(mx) * stretch * 0.45, 0.95, 1.06);
    tx.set(pullX);
    ty.set(pullY);
    sx.set(targetSx);
    sy.set(targetSy);
  }
};

const onPointerEnter = () => {
  isHovered.value = true;
};

const onPointerLeave = () => {
  isHovered.value = false;
  isPressed.value = false;
  if (isElasticActive.value) {
    tx.set(0);
    ty.set(0);
    sx.set(1);
    sy.set(1);
  }
};

const onPointerDown = () => {
  if (!props.interactive) return;
  isPressed.value = true;
  if (isElasticActive.value) {
    sx.set(0.965);
    sy.set(0.965);
  }
};

const onPointerUp = () => {
  if (!props.interactive) return;
  isPressed.value = false;
  if (isElasticActive.value) {
    sx.set(1);
    sy.set(1);
  }
};

watch(
  () => props.interactive,
  (v) => {
    if (!v) {
      isPressed.value = false;
      sx.set(1);
      sy.set(1);
    }
  },
);

const effectiveScale = computed(() =>
  props.overLight ? props.displacementScale * 0.5 : props.displacementScale,
);
const aberration = computed(() => clamp(props.aberrationIntensity, 0, 4));
const edgeBlurStd = computed(() => Math.max(0.1, 0.35 - aberration.value * 0.05));
const greenScale = computed(() => effectiveScale.value * (1 - aberration.value * 0.05));
const blueScale = computed(() => effectiveScale.value * (1 - aberration.value * 0.1));

const rootStyle = computed(() => {
  const base: Record<string, string> = {
    borderRadius: `${props.cornerRadius}px`,
  };
  if (isElasticActive.value) {
    base.transform = `translate3d(${tx.value.value.toFixed(2)}px, ${ty.value.value.toFixed(2)}px, 0) scale(${sx.value.value.toFixed(4)}, ${sy.value.value.toFixed(4)})`;
  }
  return base;
});

const warpStyle = computed(() => {
  if (!isLiquidActive.value) return {};
  const blur = Math.max(0, props.blurAmount);
  const sat = Math.max(100, props.saturation);
  const styles: Record<string, string> = {
    backdropFilter: `blur(${blur}px) saturate(${sat}%) brightness(${props.overLight ? 1.02 : 1.08})`,
    WebkitBackdropFilter: `blur(${blur}px) saturate(${sat}%) brightness(${props.overLight ? 1.02 : 1.08})`,
  };
  if (isRefractionActive.value && mapUrl.value) {
    styles.filter = `url(#${filterId})`;
  }
  return styles;
});
</script>

<template>
  <component
    :is="tag"
    ref="rootRef"
    class="zgy-liquid"
    :class="{
      'zgy-liquid--active': isLiquidActive,
      'zgy-liquid--light': isLight,
      'zgy-liquid--refracting': isRefractionActive,
      'zgy-liquid--flat': !isLiquidActive,
      'zgy-liquid--interactive': interactive,
      'zgy-liquid--hovered': isHovered,
      'zgy-liquid--pressed': isPressed,
    }"
    :style="rootStyle"
    @pointerenter="onPointerEnter"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
    @pointerdown="onPointerDown"
    @pointerup="onPointerUp"
    @pointercancel="onPointerLeave"
  >
    <svg
      v-if="isRefractionActive && mapUrl"
      class="zgy-liquid__defs"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <filter
          :id="filterId"
          x="-30%"
          y="-30%"
          width="160%"
          height="160%"
          color-interpolation-filters="sRGB"
        >
          <feImage
            :href="mapUrl"
            x="0"
            y="0"
            width="100%"
            height="100%"
            preserveAspectRatio="none"
            result="DISPLACEMENT_MAP"
          />

          <!-- Red channel refraction (center of SDF map is neutral 0.5 so center stays clean & symmetric) -->
          <feDisplacementMap
            in="SourceGraphic"
            in2="DISPLACEMENT_MAP"
            :scale="effectiveScale"
            xChannelSelector="R"
            yChannelSelector="B"
            result="RED_DISPLACED"
          />
          <feColorMatrix
            in="RED_DISPLACED"
            type="matrix"
            values="1 0 0 0 0
                    0 0 0 0 0
                    0 0 0 0 0
                    0 0 0 1 0"
            result="RED_CHANNEL"
          />

          <!-- Green channel refraction -->
          <feDisplacementMap
            in="SourceGraphic"
            in2="DISPLACEMENT_MAP"
            :scale="greenScale"
            xChannelSelector="R"
            yChannelSelector="B"
            result="GREEN_DISPLACED"
          />
          <feColorMatrix
            in="GREEN_DISPLACED"
            type="matrix"
            values="0 0 0 0 0
                    0 1 0 0 0
                    0 0 0 0 0
                    0 0 0 1 0"
            result="GREEN_CHANNEL"
          />

          <!-- Blue channel refraction -->
          <feDisplacementMap
            in="SourceGraphic"
            in2="DISPLACEMENT_MAP"
            :scale="blueScale"
            xChannelSelector="R"
            yChannelSelector="B"
            result="BLUE_DISPLACED"
          />
          <feColorMatrix
            in="BLUE_DISPLACED"
            type="matrix"
            values="0 0 0 0 0
                    0 0 0 0 0
                    0 0 1 0 0
                    0 0 0 1 0"
            result="BLUE_CHANNEL"
          />

          <feBlend in="GREEN_CHANNEL" in2="BLUE_CHANNEL" mode="screen" result="GB_COMBINED" />
          <feBlend in="RED_CHANNEL" in2="GB_COMBINED" mode="screen" result="RGB_COMBINED" />
          <feGaussianBlur
            in="RGB_COMBINED"
            :stdDeviation="edgeBlurStd"
          />
        </filter>
      </defs>
    </svg>

    <div class="zgy-liquid__shell">
      <span v-if="isLiquidActive" class="zgy-liquid__warp" :style="warpStyle" aria-hidden="true" />
      <span v-if="isLiquidActive && overLight" class="zgy-liquid__veil" aria-hidden="true" />
      <span v-if="isLiquidActive" class="zgy-liquid__specular" aria-hidden="true" />
      <div class="zgy-liquid__content">
        <slot />
      </div>
    </div>

    <!-- Dual stacked pointer-reactive bevel rims (screen + overlay) adapted from rdev/liquid-glass-react. -->
    <span v-if="isLiquidActive" class="zgy-liquid__rim zgy-liquid__rim--screen" aria-hidden="true" />
    <span v-if="isLiquidActive" class="zgy-liquid__rim zgy-liquid__rim--overlay" aria-hidden="true" />
  </component>
</template>

<style scoped>
.zgy-liquid {
  position: relative;
  display: inline-flex;
  isolation: isolate;
  box-sizing: border-box;
  will-change: transform;
  --zgy-lg-px: 50%;
  --zgy-lg-py: 18%;
  --zgy-lg-rim-angle: 135deg;
  --zgy-lg-rim-s1: 33%;
  --zgy-lg-rim-s2: 66%;
  --zgy-lg-rim-alpha: 0.44;
}

.zgy-liquid--interactive {
  cursor: pointer;
}

.zgy-liquid--active {
  box-shadow:
    0 18px 46px rgba(0, 0, 0, 0.28),
    0 4px 14px rgba(0, 0, 0, 0.14);
}

.zgy-liquid--light.zgy-liquid--active {
  box-shadow:
    0 14px 36px rgba(18, 38, 62, 0.16),
    0 3px 10px rgba(18, 38, 62, 0.08);
}

.zgy-liquid--flat {
  background: var(--zgy-surface);
  border: 1px solid var(--zgy-soft-border);
  box-shadow: var(--zgy-shadow-surface);
  will-change: auto;
}

.zgy-liquid__defs {
  position: absolute;
  width: 0;
  height: 0;
  overflow: hidden;
  pointer-events: none;
}

.zgy-liquid__shell {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  border-radius: inherit;
  overflow: hidden;
  isolation: isolate;
}

.zgy-liquid--active .zgy-liquid__shell {
  box-shadow:
    inset 0 0 14px rgba(255, 255, 255, 0.20),
    inset 0 1.5px 3px rgba(255, 255, 255, 0.54),
    inset 0 -1.5px 3px rgba(255, 255, 255, 0.22);
}

.zgy-liquid--light.zgy-liquid--active .zgy-liquid__shell {
  box-shadow:
    inset 0 0 14px rgba(255, 255, 255, 0.56),
    inset 0 1.5px 3px rgba(255, 255, 255, 0.90),
    inset 0 -1.5px 3px rgba(255, 255, 255, 0.42);
}

.zgy-liquid__warp {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  background: linear-gradient(
    148deg,
    rgba(255, 255, 255, 0.22) 0%,
    rgba(255, 255, 255, 0.08) 46%,
    rgba(255, 255, 255, 0.12) 100%
  );
  z-index: 0;
}

.zgy-liquid--light .zgy-liquid__warp {
  background: linear-gradient(
    148deg,
    rgba(255, 255, 255, 0.42) 0%,
    rgba(255, 255, 255, 0.18) 50%,
    rgba(255, 255, 255, 0.28) 100%
  );
}

.zgy-liquid__veil {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  background: rgba(8, 10, 16, 0.24);
  z-index: 0;
}

.zgy-liquid__specular {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  mix-blend-mode: overlay;
  opacity: 0.45;
  transition: opacity 200ms var(--zgy-ease-smooth);
  background: radial-gradient(
    180px circle at var(--zgy-lg-px) var(--zgy-lg-py),
    rgba(255, 255, 255, 0.56) 0%,
    rgba(190, 220, 255, 0.16) 40%,
    transparent 74%
  );
  z-index: 1;
}

.zgy-liquid--hovered .zgy-liquid__specular {
  opacity: 0.85;
}

.zgy-liquid--pressed .zgy-liquid__specular {
  opacity: 1;
}

.zgy-liquid__content {
  position: relative;
  z-index: 2;
}

.zgy-liquid__rim {
  position: absolute;
  inset: 0;
  padding: 1.5px;
  border-radius: inherit;
  pointer-events: none;
  z-index: 3;
  -webkit-mask:
    linear-gradient(#000 0 0) content-box,
    linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask:
    linear-gradient(#000 0 0) content-box,
    linear-gradient(#000 0 0);
  mask-composite: exclude;
}

.zgy-liquid__rim--screen {
  mix-blend-mode: screen;
  opacity: 0.20;
  background: linear-gradient(
    var(--zgy-lg-rim-angle),
    rgba(255, 255, 255, 0) 0%,
    rgba(255, 255, 255, 0.14) var(--zgy-lg-rim-s1),
    rgba(255, 255, 255, var(--zgy-lg-rim-alpha)) var(--zgy-lg-rim-s2),
    rgba(182, 218, 255, 0.06) 100%
  );
}

.zgy-liquid__rim--overlay {
  opacity: 0.94;
  background: linear-gradient(
    var(--zgy-lg-rim-angle),
    rgba(255, 255, 255, 0.22) 0%,
    rgba(255, 255, 255, 0.52) var(--zgy-lg-rim-s1),
    rgba(255, 255, 255, 0.78) var(--zgy-lg-rim-s2),
    rgba(255, 255, 255, 0.34) 100%
  );
}

[data-zgy-quality="reduced"] .zgy-liquid__rim--screen {
  display: none;
}

[data-zgy-motion="reduced"] .zgy-liquid__specular {
  transition-duration: 0ms;
}
</style>
