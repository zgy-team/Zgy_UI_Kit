import { computed, readonly, ref } from "vue";
import type { ZgyQualityTier } from "@zgy-ui/tokens";

export type ZgyQualityMode = "auto" | ZgyQualityTier;

export interface ZgyPerformanceSnapshot {
  mode: ZgyQualityMode;
  tier: ZgyQualityTier;
  sampleCount: number;
  medianMs: number;
  p95Ms: number;
  downgrades: number;
  recoveries: number;
}

const MAX_SAMPLES = 16;
const SLOW_FRAME_MS = 34;
const FAST_FRAME_MS = 20;
const DOWNGRADE_STREAK = 4;
const RECOVERY_STREAK = 8;

/** Zero-idle-timer adaptive quality guard mirroring Python's zgy_ui.performance.
 * Uses hysteresis so isolated 1–2 frame spikes never oscillate quality tiers.
 */
export function usePerformanceGuard(initialMode: ZgyQualityMode = "auto") {
  const mode = ref<ZgyQualityMode>(initialMode);
  const autoTier = ref<ZgyQualityTier>("full");
  const samples = ref<number[]>([]);
  const slowStreak = ref(0);
  const fastStreak = ref(0);
  const downgrades = ref(0);
  const recoveries = ref(0);

  const tier = computed<ZgyQualityTier>(() =>
    mode.value === "auto" ? autoTier.value : mode.value,
  );

  const setMode = (next: ZgyQualityMode) => {
    mode.value = next;
    slowStreak.value = 0;
    fastStreak.value = 0;
    if (next === "auto") {
      autoTier.value = "full";
    }
  };

  const recordFrameTime = (ms: number): ZgyQualityTier => {
    if (!Number.isFinite(ms) || ms < 0) return tier.value;
    const next = [...samples.value, ms];
    if (next.length > MAX_SAMPLES) next.shift();
    samples.value = next;

    if (mode.value !== "auto") return tier.value;

    if (ms > SLOW_FRAME_MS) {
      slowStreak.value += 1;
      fastStreak.value = 0;
      if (slowStreak.value >= DOWNGRADE_STREAK) {
        slowStreak.value = 0;
        if (autoTier.value === "full") {
          autoTier.value = "reduced";
          downgrades.value += 1;
        } else if (autoTier.value === "reduced") {
          autoTier.value = "minimal";
          downgrades.value += 1;
        }
      }
    } else if (ms < FAST_FRAME_MS) {
      fastStreak.value += 1;
      slowStreak.value = 0;
      if (fastStreak.value >= RECOVERY_STREAK) {
        fastStreak.value = 0;
        if (autoTier.value === "minimal") {
          autoTier.value = "reduced";
          recoveries.value += 1;
        } else if (autoTier.value === "reduced") {
          autoTier.value = "full";
          recoveries.value += 1;
        }
      }
    } else {
      slowStreak.value = 0;
      fastStreak.value = 0;
    }

    return tier.value;
  };

  const snapshot = (): ZgyPerformanceSnapshot => {
    const sorted = [...samples.value].sort((a, b) => a - b);
    const med = sorted.length ? sorted[Math.floor(sorted.length / 2)] : 0;
    const p95 = sorted.length
      ? sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))]
      : 0;
    return {
      mode: mode.value,
      tier: tier.value,
      sampleCount: sorted.length,
      medianMs: Number(med.toFixed(2)),
      p95Ms: Number(p95.toFixed(2)),
      downgrades: downgrades.value,
      recoveries: recoveries.value,
    };
  };

  const reset = () => {
    mode.value = "auto";
    autoTier.value = "full";
    samples.value = [];
    slowStreak.value = 0;
    fastStreak.value = 0;
    downgrades.value = 0;
    recoveries.value = 0;
  };

  return {
    mode: readonly(mode),
    tier,
    setMode,
    recordFrameTime,
    snapshot,
    reset,
  };
}
