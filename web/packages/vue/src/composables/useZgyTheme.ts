import { computed, inject, provide, ref, watchEffect, type ComputedRef, type InjectionKey, type Ref } from "vue";
import { normalizeThemeId, type ZgyQualityTier, type ZgyThemeId, type ZgyThemeInput } from "@zgy-ui/tokens";
import { supportsSvgBackdropRefraction } from "../utils/liquidDisplacement";

export interface ZgyThemeContext {
  theme: ComputedRef<ZgyThemeId>;
  quality: ComputedRef<ZgyQualityTier>;
  reducedMotion: ComputedRef<boolean>;
  effectiveMotionReduced: ComputedRef<boolean>;
  refractActive: ComputedRef<boolean>;
  setTheme: (next: ZgyThemeInput) => void;
  setQuality: (next: ZgyQualityTier) => void;
  setReducedMotion: (next: boolean) => void;
}

export const ZGY_THEME_KEY: InjectionKey<ZgyThemeContext> = Symbol("zgy-theme");
export const ZGY_OVERLAY_Z_KEY: InjectionKey<ComputedRef<number>> = Symbol("zgy-overlay-z");

/** Reports whether a theme ID uses optical Liquid Glass rendering. */
export function isLiquidTheme(id: ZgyThemeId): boolean {
  return id === "liquid-dark" || id === "liquid-light";
}

/** Resolves the stacking z-index for teleported dropdowns, menus, and popovers. */
export function useOverlayZIndex(): ComputedRef<number> {
  return inject(
    ZGY_OVERLAY_Z_KEY,
    computed(() => 100),
  );
}

export function syncPortalElementAttrs(el: Element | null, attrs: Record<string, string>) {
  if (!el) return;
  for (const [key, value] of Object.entries(attrs)) {
    el.setAttribute(key, value);
  }
}

export function applyWebTheme(
  el: HTMLElement,
  theme: ZgyThemeInput,
  quality: ZgyQualityTier = "full",
  reducedMotion?: boolean,
): ZgyThemeId {
  const normalized = normalizeThemeId(theme);
  el.setAttribute("data-zgy-theme", normalized);
  el.setAttribute("data-zgy-quality", quality);
  el.setAttribute(
    "data-zgy-refract",
    isLiquidTheme(normalized) && quality === "full" && supportsSvgBackdropRefraction() ? "on" : "off",
  );
  if (reducedMotion === true) {
    el.setAttribute("data-zgy-motion", "reduced");
  } else if (reducedMotion === false) {
    el.setAttribute("data-zgy-motion", "full");
  } else {
    el.removeAttribute("data-zgy-motion");
  }
  return normalized;
}

export function createZgyThemeContext(
  themeRef: Ref<ZgyThemeInput>,
  qualityRef: Ref<ZgyQualityTier>,
  reducedMotionRef: Ref<boolean>,
  systemReduced: Ref<boolean>,
): ZgyThemeContext {
  const theme = computed(() => normalizeThemeId(themeRef.value));
  const quality = computed(() => qualityRef.value);
  const reducedMotion = computed(() => reducedMotionRef.value);
  const effectiveMotionReduced = computed(
    () => reducedMotionRef.value || systemReduced.value || qualityRef.value === "minimal",
  );
  const refractActive = computed(
    () => isLiquidTheme(theme.value) && quality.value === "full" && supportsSvgBackdropRefraction(),
  );

  const ctx: ZgyThemeContext = {
    theme,
    quality,
    reducedMotion,
    effectiveMotionReduced,
    refractActive,
    setTheme: (next) => {
      themeRef.value = normalizeThemeId(next);
    },
    setQuality: (next) => {
      qualityRef.value = next;
    },
    setReducedMotion: (next) => {
      reducedMotionRef.value = next;
    },
  };
  provide(ZGY_THEME_KEY, ctx);
  return ctx;
}

export function useZgyTheme(): ZgyThemeContext {
  const existing = inject(ZGY_THEME_KEY, null);
  if (existing) return existing;

  // Fallback for standalone component usage outside ZThemeProvider.
  const fallbackTheme = ref<ZgyThemeId>("liquid-dark");
  const fallbackQuality = ref<ZgyQualityTier>("full");
  const fallbackReduced = ref(false);
  const refractActive = computed(
    () => isLiquidTheme(fallbackTheme.value) && fallbackQuality.value === "full" && supportsSvgBackdropRefraction(),
  );
  return {
    theme: computed(() => fallbackTheme.value),
    quality: computed(() => fallbackQuality.value),
    reducedMotion: computed(() => fallbackReduced.value),
    effectiveMotionReduced: computed(() => fallbackReduced.value || fallbackQuality.value === "minimal"),
    refractActive,
    setTheme: (next) => {
      fallbackTheme.value = normalizeThemeId(next);
    },
    setQuality: (next) => {
      fallbackQuality.value = next;
    },
    setReducedMotion: (next) => {
      fallbackReduced.value = next;
    },
  };
}

/** Attributes to stamp onto Teleported overlay roots so they inherit scoped tokens. */
export function usePortalAttrs() {
  const ctx = useZgyTheme();
  return computed(() => ({
    "data-zgy-portal": "",
    "data-zgy-theme": ctx.theme.value,
    "data-zgy-quality": ctx.quality.value,
    "data-zgy-motion": ctx.effectiveMotionReduced.value ? "reduced" : "full",
    "data-zgy-refract": ctx.refractActive.value ? "on" : "off",
  }));
}

export function syncElementTheme(elRef: Ref<HTMLElement | null>) {
  const ctx = useZgyTheme();
  watchEffect(() => {
    if (elRef.value) {
      applyWebTheme(
        elRef.value,
        ctx.theme.value,
        ctx.quality.value,
        ctx.effectiveMotionReduced.value,
      );
    }
  });
}
