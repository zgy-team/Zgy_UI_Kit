import "@zgy-ui/tokens/tokens.css";
import "@zgy-ui/tokens/base.css";
import "./styles/materials.css";

// Re-export tokens & helpers for consumer convenience.
export {
  TOKENS_SCHEMA,
  TOKENS_VERSION,
  THEME_IDS,
  QUALITY_TIERS,
  THEME_ALIASES,
  THEMES,
  TOKENS,
  ZGY_ICONS,
  normalizeThemeId,
} from "@zgy-ui/tokens";
export type {
  ZgyThemeId,
  ZgyThemeInput,
  ZgyQualityTier,
  ZgyThemeMap,
  ZgyThemeDefinition,
  ZgyIconName,
} from "@zgy-ui/tokens";

// Theme & interaction composables.
export {
  ZGY_THEME_KEY,
  applyWebTheme,
  useZgyTheme,
  usePortalAttrs,
} from "./composables/useZgyTheme";
export type { ZgyThemeContext } from "./composables/useZgyTheme";
export { useReducedMotion } from "./composables/useReducedMotion";
export { usePointerSpecular } from "./composables/usePointerSpecular";

// Base components.
export { default as ZThemeProvider } from "./components/ZThemeProvider.vue";
export { default as ZIcon } from "./components/ZIcon.vue";
export { default as ZButton } from "./components/ZButton.vue";
export { default as ZInput } from "./components/ZInput.vue";
export { default as ZTextarea } from "./components/ZTextarea.vue";
export { default as ZNumberInput } from "./components/ZNumberInput.vue";
export { default as ZSlider } from "./components/ZSlider.vue";
export { default as ZCheckbox } from "./components/ZCheckbox.vue";
export { default as ZSwitch } from "./components/ZSwitch.vue";
export { default as ZSearchField } from "./components/ZSearchField.vue";
export { default as ZDivider } from "./components/ZDivider.vue";
export { default as ZBadge } from "./components/ZBadge.vue";
export { default as ZProgress } from "./components/ZProgress.vue";
export { default as ZCard } from "./components/ZCard.vue";
export { default as ZEmptyState } from "./components/ZEmptyState.vue";

// Component prop types.
export type { ZThemeProviderProps } from "./components/ZThemeProvider.vue";
export type { ZIconProps } from "./components/ZIcon.vue";
export type { ZButtonProps, ZButtonSize, ZButtonVariant } from "./components/ZButton.vue";
export type { ZInputProps, ZInputSize, ZInputStatus } from "./components/ZInput.vue";
export type { ZTextareaProps } from "./components/ZTextarea.vue";
export type { ZNumberInputProps } from "./components/ZNumberInput.vue";
export type { ZSliderProps } from "./components/ZSlider.vue";
export type { ZCheckboxProps } from "./components/ZCheckbox.vue";
export type { ZSwitchProps } from "./components/ZSwitch.vue";
export type { ZSearchFieldProps } from "./components/ZSearchField.vue";
export type { ZDividerProps } from "./components/ZDivider.vue";
export type { ZBadgeProps, ZBadgeTone } from "./components/ZBadge.vue";
export type { ZProgressProps, ZProgressTone } from "./components/ZProgress.vue";
export type { ZCardProps } from "./components/ZCard.vue";
export type { ZEmptyStateProps } from "./components/ZEmptyState.vue";
