import "@zgy-ui/tokens/tokens.css";
import "@zgy-ui/tokens/base.css";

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

// Theme, interaction & feedback composables.
export {
  ZGY_THEME_KEY,
  applyWebTheme,
  isLiquidTheme,
  useZgyTheme,
  usePortalAttrs,
} from "./composables/useZgyTheme";
export type { ZgyThemeContext } from "./composables/useZgyTheme";
export { useReducedMotion } from "./composables/useReducedMotion";
export { matchesShortcut, useShortcuts } from "./composables/useShortcuts";
export type { ZShortcutBinding } from "./composables/useShortcuts";
export { usePointerSpecular } from "./composables/usePointerSpecular";
export { useSpring } from "./composables/useSpring";
export type { ZgySpringOptions } from "./composables/useSpring";
export { useToast, pushToast, dismissToast, clearToasts } from "./composables/useToast";
export type { ZToastAction, ZToastItem, ZToastTone } from "./composables/useToast";
export { usePerformanceGuard } from "./composables/usePerformanceGuard";
export type { ZgyPerformanceSnapshot, ZgyQualityMode } from "./composables/usePerformanceGuard";

// Base components.
export { default as ZThemeProvider } from "./components/ZThemeProvider.vue";
export { default as ZIcon } from "./components/ZIcon.vue";
export { default as ZKbd } from "./components/ZKbd.vue";
export { default as ZButton } from "./components/ZButton.vue";
export { default as ZSplitButton } from "./components/ZSplitButton.vue";
export { default as ZInput } from "./components/ZInput.vue";
export { default as ZTextarea } from "./components/ZTextarea.vue";
export { default as ZNumberInput } from "./components/ZNumberInput.vue";
export { default as ZSlider } from "./components/ZSlider.vue";
export { default as ZRangeSlider } from "./components/ZRangeSlider.vue";
export { default as ZCheckbox } from "./components/ZCheckbox.vue";
export { default as ZRadioGroup } from "./components/ZRadioGroup.vue";
export { default as ZSwitch } from "./components/ZSwitch.vue";
export { default as ZSearchField } from "./components/ZSearchField.vue";
export { default as ZColorPicker } from "./components/ZColorPicker.vue";
export { default as ZTagInput } from "./components/ZTagInput.vue";
export { default as ZDropZone } from "./components/ZDropZone.vue";
export { default as ZDivider } from "./components/ZDivider.vue";
export { default as ZBadge } from "./components/ZBadge.vue";
export { default as ZAlert } from "./components/ZAlert.vue";
export { default as ZSkeleton } from "./components/ZSkeleton.vue";
export { default as ZProgress } from "./components/ZProgress.vue";
export { default as ZCard } from "./components/ZCard.vue";
export { default as ZLiquidGlass } from "./components/ZLiquidGlass.vue";
export { default as ZEmptyState } from "./components/ZEmptyState.vue";
export {
  generateLiquidDisplacementMap,
  supportsSvgBackdropRefraction,
} from "./utils/liquidDisplacement";
export type { ZLiquidGlassMode } from "./utils/liquidDisplacement";

// Navigation & layout components.
export { default as ZSidebar } from "./components/ZSidebar.vue";
export { default as ZToolbar } from "./components/ZToolbar.vue";
export { default as ZStatusBar } from "./components/ZStatusBar.vue";
export { default as ZTabs } from "./components/ZTabs.vue";
export { default as ZSegmentedControl } from "./components/ZSegmentedControl.vue";
export { default as ZAccordion } from "./components/ZAccordion.vue";
export { default as ZStepper } from "./components/ZStepper.vue";
export { default as ZPagination } from "./components/ZPagination.vue";
export { default as ZCodeBlock } from "./components/ZCodeBlock.vue";
export { default as ZSplitPane } from "./components/ZSplitPane.vue";

// Overlays & feedback components.
export { default as ZSelect } from "./components/ZSelect.vue";
export { default as ZMultiSelect } from "./components/ZMultiSelect.vue";
export { default as ZMenu } from "./components/ZMenu.vue";
export { default as ZContextMenu } from "./components/ZContextMenu.vue";
export { default as ZPopover } from "./components/ZPopover.vue";
export { default as ZConfirmPopover } from "./components/ZConfirmPopover.vue";
export { default as ZDialog } from "./components/ZDialog.vue";
export { default as ZDrawer } from "./components/ZDrawer.vue";
export { default as ZTitleBar } from "./components/ZTitleBar.vue";
export { default as ZInspector } from "./components/ZInspector.vue";
export { default as ZPropertyRow } from "./components/ZPropertyRow.vue";
export { default as ZTooltip } from "./components/ZTooltip.vue";
export { default as ZToastContainer } from "./components/ZToastContainer.vue";

// High-density virtualized data & console components.
export { default as ZList } from "./components/ZList.vue";
export { default as ZVirtualGrid } from "./components/ZVirtualGrid.vue";
export { default as ZTable } from "./components/ZTable.vue";
export { default as ZTree } from "./components/ZTree.vue";
export { default as ZLogView } from "./components/ZLogView.vue";

// Purely visual node-editor primitives (also exported from @zgy-ui/vue/graph).
export {
  ZGraphCanvas,
  ZGraphGroup,
  ZGraphMarquee,
  ZGraphMinimap,
  ZGraphNode,
  ZGraphPort,
  ZGraphEdge,
  ZBreadcrumb,
  ZCommandSearch,
  normalizeRect,
  rectsIntersect,
  selectIdsInRect,
  computeItemsBounds,
  snapToGrid,
  snapPointToGrid,
  computeViewportRect,
} from "./graph/index";

// Import materials after component exports so Vite emits Liquid Glass overrides after scoped CSS.
import "./styles/materials.css";
export type {
  ZGraphCanvasProps,
  ZGraphViewport,
  ZGraphGroupProps,
  ZGraphGroupTone,
  ZGraphMarqueeProps,
  ZGraphMinimapNode,
  ZGraphMinimapProps,
  ZGraphMinimapViewport,
  ZGraphNodeProps,
  ZGraphNodeStatus,
  ZGraphPortProps,
  ZGraphPortShape,
  ZGraphPortTone,
  ZGraphEdgeProps,
  ZBreadcrumbItem,
  ZBreadcrumbProps,
  ZCommandSearchItem,
  ZCommandSearchProps,
  ZGraphRect,
  ZGraphBounds,
  ZGraphBoundableItem,
} from "./graph/index";

// Component prop types.
export type { ZThemeProviderProps } from "./components/ZThemeProvider.vue";
export type { ZIconProps } from "./components/ZIcon.vue";
export type { ZKbdProps } from "./components/ZKbd.vue";
export type { ZButtonProps, ZButtonSize, ZButtonVariant } from "./components/ZButton.vue";
export type { ZSplitButtonProps } from "./components/ZSplitButton.vue";
export type { ZInputProps, ZInputSize, ZInputStatus } from "./components/ZInput.vue";
export type { ZTextareaProps } from "./components/ZTextarea.vue";
export type { ZNumberInputProps } from "./components/ZNumberInput.vue";
export type { ZSliderProps } from "./components/ZSlider.vue";
export type { ZRangeSliderProps } from "./components/ZRangeSlider.vue";
export type { ZCheckboxProps } from "./components/ZCheckbox.vue";
export type { ZRadioGroupProps, ZRadioOption } from "./components/ZRadioGroup.vue";
export type { ZSwitchProps } from "./components/ZSwitch.vue";
export type { ZSearchFieldProps } from "./components/ZSearchField.vue";
export type { ZColorPickerProps } from "./components/ZColorPicker.vue";
export type { ZTagInputProps } from "./components/ZTagInput.vue";
export type { ZDropZoneProps } from "./components/ZDropZone.vue";
export type { ZDividerProps } from "./components/ZDivider.vue";
export type { ZBadgeProps, ZBadgeTone } from "./components/ZBadge.vue";
export type { ZAlertProps, ZAlertTone } from "./components/ZAlert.vue";
export type { ZSkeletonProps } from "./components/ZSkeleton.vue";
export type { ZProgressProps, ZProgressTone } from "./components/ZProgress.vue";
export type { ZCardProps } from "./components/ZCard.vue";
export type { ZLiquidGlassProps } from "./components/ZLiquidGlass.vue";
export type { ZEmptyStateProps } from "./components/ZEmptyState.vue";
export type { ZSidebarItem, ZSidebarProps } from "./components/ZSidebar.vue";
export type { ZToolbarProps } from "./components/ZToolbar.vue";
export type { ZStatusBarProps, ZStatusTone } from "./components/ZStatusBar.vue";
export type { ZTabItem, ZTabsProps } from "./components/ZTabs.vue";
export type {
  ZSegmentedOption,
  ZSegmentedSize,
  ZSegmentedControlProps,
} from "./components/ZSegmentedControl.vue";
export type { ZAccordionItem, ZAccordionProps } from "./components/ZAccordion.vue";
export type { ZStepItem, ZStepperProps } from "./components/ZStepper.vue";
export type { ZPaginationProps } from "./components/ZPagination.vue";
export type { ZCodeBlockProps } from "./components/ZCodeBlock.vue";
export type { ZSplitPaneProps } from "./components/ZSplitPane.vue";
export type { ZSelectOption, ZSelectProps } from "./components/ZSelect.vue";
export type { ZMultiSelectProps } from "./components/ZMultiSelect.vue";
export type { ZMenuItem, ZMenuProps } from "./components/ZMenu.vue";
export type { ZContextMenuProps } from "./components/ZContextMenu.vue";
export type { ZPopoverProps } from "./components/ZPopover.vue";
export type { ZConfirmPopoverProps } from "./components/ZConfirmPopover.vue";
export type { ZDialogProps } from "./components/ZDialog.vue";
export type { ZDrawerProps } from "./components/ZDrawer.vue";
export type { ZTitleBarProps } from "./components/ZTitleBar.vue";
export type { ZInspectorProps } from "./components/ZInspector.vue";
export type { ZPropertyRowProps } from "./components/ZPropertyRow.vue";
export type { ZTooltipProps } from "./components/ZTooltip.vue";
export type { ZListProps } from "./components/ZList.vue";
export type { ZVirtualGridProps } from "./components/ZVirtualGrid.vue";
export type { ZTableColumn, ZTableProps } from "./components/ZTable.vue";
export type { ZTreeNode, ZTreeProps } from "./components/ZTree.vue";
export type { ZLogEntry, ZLogLevel, ZLogViewProps } from "./components/ZLogView.vue";
