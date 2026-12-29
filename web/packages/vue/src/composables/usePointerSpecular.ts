import { onBeforeUnmount, ref } from "vue";
import { useZgyTheme } from "./useZgyTheme";

/** Coalesced rAF pointer-tracking specular sheen for Liquid Glass controls.
 * Strictly zero layout thrash, zero timers when idle, auto-disabled in flat / reduced / minimal modes.
 */
export function usePointerSpecular() {
  const ctx = useZgyTheme();
  const isHovered = ref(false);
  let rafId = 0;
  let targetEl: HTMLElement | null = null;
  let nextX = 0;
  let nextY = 0;

  const flush = () => {
    rafId = 0;
    if (!targetEl) return;
    targetEl.style.setProperty("--zgy-px", `${nextX.toFixed(1)}px`);
    targetEl.style.setProperty("--zgy-py", `${nextY.toFixed(1)}px`);
  };

  const active = () =>
    ctx.theme.value === "liquid-dark" &&
    ctx.quality.value === "full" &&
    !ctx.effectiveMotionReduced.value;

  const onPointerEnter = (e: PointerEvent) => {
    isHovered.value = true;
    if (!active()) return;
    targetEl = e.currentTarget as HTMLElement | null;
    if (targetEl) {
      const rect = targetEl.getBoundingClientRect();
      nextX = e.clientX - rect.left;
      nextY = e.clientY - rect.top;
      if (!rafId) rafId = requestAnimationFrame(flush);
    }
  };

  const onPointerMove = (e: PointerEvent) => {
    if (!active()) return;
    targetEl = e.currentTarget as HTMLElement | null;
    if (!targetEl) return;
    const rect = targetEl.getBoundingClientRect();
    nextX = e.clientX - rect.left;
    nextY = e.clientY - rect.top;
    if (!rafId) rafId = requestAnimationFrame(flush);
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
