// Purely geometric helpers for node-graph canvas framing and marquee selection.
export interface ZGraphRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface ZGraphBounds {
  minX: number;
  minY: number;
  maxX: number;
  maxY: number;
}

export interface ZGraphBoundableItem extends ZGraphRect {
  id: string;
}

export function normalizeRect(x1: number, y1: number, x2: number, y2: number): ZGraphRect {
  return {
    x: Math.min(x1, x2),
    y: Math.min(y1, y2),
    width: Math.abs(x2 - x1),
    height: Math.abs(y2 - y1),
  };
}

export function rectsIntersect(a: ZGraphRect, b: ZGraphRect): boolean {
  return (
    a.x <= b.x + b.width &&
    a.x + a.width >= b.x &&
    a.y <= b.y + b.height &&
    a.y + a.height >= b.y
  );
}

export function selectIdsInRect(
  items: readonly ZGraphBoundableItem[],
  rect: ZGraphRect,
): string[] {
  const result: string[] = [];
  for (const item of items) {
    if (rectsIntersect(item, rect)) result.push(item.id);
  }
  return result;
}

export function computeItemsBounds(items: readonly ZGraphRect[]): ZGraphBounds | null {
  if (items.length === 0) return null;
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const item of items) {
    if (item.x < minX) minX = item.x;
    if (item.y < minY) minY = item.y;
    if (item.x + item.width > maxX) maxX = item.x + item.width;
    if (item.y + item.height > maxY) maxY = item.y + item.height;
  }
  return { minX, minY, maxX, maxY };
}

export function snapToGrid(value: number, gridSize: number): number {
  if (!Number.isFinite(gridSize) || gridSize <= 0) return value;
  return Math.round(value / gridSize) * gridSize;
}

export function snapPointToGrid(
  x: number,
  y: number,
  gridSize: number,
): { x: number; y: number } {
  return {
    x: snapToGrid(x, gridSize),
    y: snapToGrid(y, gridSize),
  };
}

export function computeViewportRect(
  x: number,
  y: number,
  width: number,
  height: number,
  zoom: number,
): ZGraphRect {
  const safeZoom = zoom > 0 && Number.isFinite(zoom) ? zoom : 1;
  return {
    x: -x / safeZoom,
    y: -y / safeZoom,
    width: Math.max(0, width) / safeZoom,
    height: Math.max(0, height) / safeZoom,
  };
}
