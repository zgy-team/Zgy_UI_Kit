// Purely visual node-editor primitives — zero workflow compilation, DCC IPC, or execution logic.
export { default as ZGraphCanvas } from "./ZGraphCanvas.vue";
export { default as ZGraphGroup } from "./ZGraphGroup.vue";
export { default as ZGraphMarquee } from "./ZGraphMarquee.vue";
export { default as ZGraphMinimap } from "./ZGraphMinimap.vue";
export { default as ZGraphNode } from "./ZGraphNode.vue";
export { default as ZGraphPort } from "./ZGraphPort.vue";
export { default as ZGraphEdge } from "./ZGraphEdge.vue";
export { default as ZBreadcrumb } from "./ZBreadcrumb.vue";
export { default as ZCommandSearch } from "./ZCommandSearch.vue";
export {
  normalizeRect,
  rectsIntersect,
  selectIdsInRect,
  computeItemsBounds,
  snapToGrid,
  snapPointToGrid,
  computeViewportRect,
} from "./geometry";

export type { ZGraphCanvasProps, ZGraphViewport } from "./ZGraphCanvas.vue";
export type { ZGraphGroupProps, ZGraphGroupTone } from "./ZGraphGroup.vue";
export type { ZGraphMarqueeProps } from "./ZGraphMarquee.vue";
export type { ZGraphMinimapNode, ZGraphMinimapProps, ZGraphMinimapViewport } from "./ZGraphMinimap.vue";
export type { ZGraphNodeProps, ZGraphNodeStatus } from "./ZGraphNode.vue";
export type { ZGraphPortProps, ZGraphPortShape, ZGraphPortTone } from "./ZGraphPort.vue";
export type { ZGraphEdgeProps } from "./ZGraphEdge.vue";
export type { ZBreadcrumbItem, ZBreadcrumbProps } from "./ZBreadcrumb.vue";
export type { ZCommandSearchItem, ZCommandSearchProps } from "./ZCommandSearch.vue";
export type { ZGraphRect, ZGraphBounds, ZGraphBoundableItem } from "./geometry";
