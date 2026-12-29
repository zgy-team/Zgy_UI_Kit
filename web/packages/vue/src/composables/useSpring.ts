import { onBeforeUnmount, readonly, ref, watch } from "vue";
import { useZgyTheme } from "./useZgyTheme";

export interface ZgySpringOptions {
  stiffness?: number;
  damping?: number;
  mass?: number;
  precision?: number;
}

/** Zero-idle-timer, interruptible damped spring solver.
 * Retains live velocity when retargeted mid-flight and settles cleanly to zero rAF loops.
 * Automatically snaps immediately when reduced motion or minimal quality is active.
 */
export function useSpring(initial: number, options: ZgySpringOptions = {}) {
  const ctx = useZgyTheme();
  const stiffness = options.stiffness ?? 380;
  const damping = options.damping ?? 30;
  const mass = options.mass ?? 1;
  const precision = options.precision ?? 0.002;

  const value = ref(initial);
  const velocity = ref(0);
  const running = ref(false);

  let target = initial;
  let rafId = 0;
  let lastTs = 0;

  const stopLoop = () => {
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    running.value = false;
  };

  const snap = (next: number) => {
    if (!Number.isFinite(next)) return;
    stopLoop();
    target = next;
    value.value = next;
    velocity.value = 0;
  };

  const tick = (now: number) => {
    if (!Number.isFinite(value.value) || !Number.isFinite(target) || !Number.isFinite(velocity.value)) {
      stopLoop();
      return;
    }
    const dt = Math.min(0.032, Math.max(0.001, (now - lastTs) / 1000));
    lastTs = now;

    const displacement = value.value - target;
    const force = -stiffness * displacement - damping * velocity.value;
    const accel = force / mass;
    const nextVel = velocity.value + accel * dt;
    const nextVal = value.value + nextVel * dt;

    if (Math.abs(nextVal - target) <= precision && Math.abs(nextVel) <= precision * 10) {
      value.value = target;
      velocity.value = 0;
      rafId = 0;
      running.value = false;
      return;
    }

    value.value = nextVal;
    velocity.value = nextVel;
    rafId = requestAnimationFrame(tick);
  };

  const set = (next: number, immediate = false) => {
    if (!Number.isFinite(next)) return;
    target = next;
    if (
      immediate ||
      ctx.effectiveMotionReduced.value ||
      typeof requestAnimationFrame !== "function"
    ) {
      snap(next);
      return;
    }
    if (!rafId) {
      running.value = true;
      lastTs = typeof performance !== "undefined" ? performance.now() : Date.now();
      rafId = requestAnimationFrame(tick);
    }
  };

  watch(
    () => ctx.effectiveMotionReduced.value,
    (reduced) => {
      if (reduced && running.value) snap(target);
    },
  );

  onBeforeUnmount(stopLoop);

  return {
    value: readonly(value),
    velocity: readonly(velocity),
    running: readonly(running),
    set,
    jump: snap,
  };
}
