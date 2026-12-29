import { onBeforeUnmount, ref } from "vue";
import { useZgyTheme } from "./useZgyTheme";

/** Coalesced rAF pointer-tracking specular highlight + opposing internal caustic bounce.
 * Strictly zero layout thrash, zero timers when idle, auto-disabled in flat / reduced / minimal modes.
 */
export function usePointerSpecular() {
  const ctx = useZgyTheme();
  const isHovered = ref(false);
  let rafId = 0;
  let targetEl: HTMLElement | null = null;
  let nextX = 0;
  let nextY = 0;
  let nextCX = 0;
  let nextCY = 0;

  const flush = () => {
    rafId = 0;
    if (!targetEl) return;
    targetEl.style.setProperty("--zgy-px", `${nextX.toFixed(1)}px`);
    targetEl.style.setProperty("--zgy-py", `${nextY.toFixed(1)}px`);
    targetEl.style.setProperty("--zgy-cx", `${nextCX.toFixed(1)}px`);
    targetEl.style.setProperty("--zgy-cy", `${nextCY.toFixed(1)}px`);
  };

  const active = () =>
    ctx.theme.value === "liquid-dark" &&
    ctx.quality.value === "full" &&
    !ctx.effectiveMotionReduced.value;

  const schedule = (e: PointerEvent) => {
    targetEl = e.currentTarget as HTMLElement | null;
    if (!targetEl) return;
    const rect = targetEl.getBoundingClientRect();
    nextX = e.clientX - rect.left;
    nextY = e.clientY - rect.top;
    nextCX = rect.width - nextX;
    nextCY = rect.height - nextY;
    if (!rafId) rafId = requestAnimationFrame(flush);
  };

  const onPointerEnter = (e: PointerEvent) => {
    isHovered.value = true;
    if (!active()) return;
    schedule(e);
  };

  const onPointerMove = (e: PointerEvent) => {
    if (!active()) return;
    schedule(e);
  };

  const onPointerLeave = () => {
    isHovered.value = false;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    targetEl = null;
  };

  onBeforeUnmount(() => {
    if (rafId) cancelAnimationFrame(rafId);
  });

  return {
    isHovered,
    onPointerEnter,
    onPointerMove,
    onPointerLeave,
  };
}
