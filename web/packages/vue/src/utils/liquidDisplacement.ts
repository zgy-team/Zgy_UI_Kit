export type ZLiquidGlassMode = "shader" | "standard" | "prominent";

export const SHARED_SURFACE_FILTER_ID = "zgy-liquid-surface-refract";
export const SHARED_PILL_FILTER_ID = "zgy-liquid-pill-refract";

const NEUTRAL_DISPLACEMENT_MAP =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

const CACHE_MAX_ENTRIES = 32;
const displacementCache = new Map<string, string>();

function smoothStep(a: number, b: number, t: number): number {
  const denom = b - a;
  if (denom === 0) return t >= b ? 1 : 0;
  const clamped = Math.max(0, Math.min(1, (t - a) / denom));
  return clamped * clamped * (3 - 2 * clamped);
}

function roundedRectSDF(x: number, y: number, halfW: number, halfH: number, radius: number): number {
  const qx = Math.abs(x) - halfW + radius;
  const qy = Math.abs(y) - halfH + radius;
  const ox = Math.max(qx, 0);
  const oy = Math.max(qy, 0);
  return Math.min(Math.max(qx, qy), 0) + Math.sqrt(ox * ox + oy * oy) - radius;
}

function quantize(value: number, min: number, max: number, step: number): number {
  const rounded = Math.round(value / step) * step;
  return Math.max(min, Math.min(max, rounded));
}

function computeDisplacementOffset(
  uvX: number,
  uvY: number,
  mode: ZLiquidGlassMode,
  cornerFactor: number,
): { dx: number; dy: number } {
  const ix = uvX - 0.5;
  const iy = uvY - 0.5;

  if (mode === "standard") {
    const dist = roundedRectSDF(ix, iy, 0.36, 0.30, Math.min(0.45, cornerFactor * 0.85));
    const bevel = smoothStep(0.32, -0.02, dist + 0.08);
    const lens = bevel * bevel * (1 - smoothStep(-0.18, -0.45, dist));
    const gain = 0.24 * lens;
    return { dx: -ix * gain, dy: -iy * gain };
  }

  if (mode === "prominent") {
    const dist = roundedRectSDF(ix, iy, 0.30, 0.24, Math.min(0.60, cornerFactor * 1.15));
    const outer = smoothStep(0.42, -0.04, dist - 0.06);
    const edgeBand = outer * (1 - smoothStep(-0.08, -0.34, dist));
    const scaled = smoothStep(0, 1, edgeBand);
    return { dx: ix * scaled * 0.58, dy: iy * scaled * 0.58 };
  }

  // "shader": convex rounded-bevel optical lens adapted from rdev/liquid-glass-react.
  // Strongest refraction sits cleanly on the outer bezel while the center remains flat for sharp text.
  const dist = roundedRectSDF(ix, iy, 0.34, 0.28, Math.min(0.55, cornerFactor));
  const rimStart = 0.14;
  const displacement = smoothStep(rimStart, -0.06, dist) * (1 - smoothStep(-0.05, -0.26, dist));
  const scaled = smoothStep(0, 1, displacement);
  return { dx: ix * scaled * 0.42, dy: iy * scaled * 0.42 };
}

/**
 * Generates and caches an SDF-based rounded-bevel displacement map as a PNG data URI.
 * Dimensions and corner radius are quantized into buckets so maps are computed once per
 * bucket and never regenerated per frame.
 */
export function generateLiquidDisplacementMap(
  width: number,
  height: number,
  mode: ZLiquidGlassMode = "shader",
  cornerRadius = 16,
): string {
  const safeW = Number.isFinite(width) && width > 0 ? width : 240;
  const safeH = Number.isFinite(height) && height > 0 ? height : 120;
  const qw = quantize(safeW, 96, 256, 32);
  const qh = quantize(safeH, 48, 256, 32);
  const minDim = Math.max(1, Math.min(safeW, safeH));
  const rBucket = Math.max(0, Math.min(5, Math.round((cornerRadius / minDim) * 10)));
  const key = `${mode}:${qw}x${qh}:r${rBucket}`;

  const cached = displacementCache.get(key);
  if (cached) return cached;

  if (typeof document === "undefined") {
    return NEUTRAL_DISPLACEMENT_MAP;
  }

  let canvas: HTMLCanvasElement;
  let ctx: CanvasRenderingContext2D | null;
  try {
    canvas = document.createElement("canvas");
    canvas.width = qw;
    canvas.height = qh;
    ctx = canvas.getContext("2d");
  } catch {
    return NEUTRAL_DISPLACEMENT_MAP;
  }

  if (!ctx || typeof ctx.createImageData !== "function") {
    return NEUTRAL_DISPLACEMENT_MAP;
  }

  const cornerFactor = Math.max(0.08, Math.min(0.5, (rBucket / 10) * 0.9));
  const raw = new Float32Array(qw * qh * 2);
  let maxAbs = 0;

  let ptr = 0;
  for (let y = 0; y < qh; y += 1) {
    const uvY = (y + 0.5) / qh;
    for (let x = 0; x < qw; x += 1) {
      const uvX = (x + 0.5) / qw;
      const { dx, dy } = computeDisplacementOffset(uvX, uvY, mode, cornerFactor);
      const px = dx * qw;
      const py = dy * qh;
      const absX = Math.abs(px);
      const absY = Math.abs(py);
      if (absX > maxAbs) maxAbs = absX;
      if (absY > maxAbs) maxAbs = absY;
      raw[ptr++] = px;
      raw[ptr++] = py;
    }
  }

  const norm = maxAbs > 1 ? maxAbs : 1;
  const imageData = ctx.createImageData(qw, qh);
  const data = imageData.data;

  ptr = 0;
  for (let y = 0; y < qh; y += 1) {
    for (let x = 0; x < qw; x += 1) {
      const dx = raw[ptr++];
      const dy = raw[ptr++];
      const edgeDist = Math.min(x, y, qw - x - 1, qh - y - 1);
      const taper = Math.min(1, edgeDist / 2);

      const r = Math.max(0, Math.min(255, Math.round(((dx * taper) / norm + 0.5) * 255)));
      const g = Math.max(0, Math.min(255, Math.round(((dy * taper) / norm + 0.5) * 255)));

      const i = (y * qw + x) * 4;
      data[i] = r; // X displacement (R channel)
      data[i + 1] = g; // Y displacement (G channel)
      data[i + 2] = g; // Y displacement mirrored to B for SVG yChannelSelector="B"
      data[i + 3] = 255;
    }
  }

  let dataUrl = "";
  try {
    ctx.putImageData(imageData, 0, 0);
    dataUrl = canvas.toDataURL("image/png");
  } catch {
    dataUrl = "";
  }

  const result = dataUrl && dataUrl.startsWith("data:image/") ? dataUrl : NEUTRAL_DISPLACEMENT_MAP;
  if (displacementCache.size >= CACHE_MAX_ENTRIES) {
    const oldestKey = displacementCache.keys().next().value;
    if (oldestKey !== undefined) displacementCache.delete(oldestKey);
  }
  displacementCache.set(key, result);
  return result;
}

/**
 * Detects Chromium/Blink engines where SVG filters on backdrop layers reliably refract
 * underlying DOM content. Firefox, Safari, SSR, and happy-dom cleanly fall back to
 * frosted backdrop-filter + Fresnel bevel rims.
 */
export function supportsSvgBackdropRefraction(): boolean {
  if (typeof navigator === "undefined" || typeof document === "undefined") return false;
  const ua = (navigator.userAgent || "").toLowerCase();
  if (!ua || ua.includes("happy-dom") || ua.includes("jsdom") || ua.includes("firefox")) {
    return false;
  }
  const isChromium = ua.includes("chrome") || ua.includes("chromium") || ua.includes("edg/");
  return isChromium;
}

/** Clears cached displacement maps (primarily for tests). */
export function clearLiquidDisplacementCache(): void {
  displacementCache.clear();
}
