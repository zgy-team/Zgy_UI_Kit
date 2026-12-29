import { onBeforeUnmount, onMounted, ref } from "vue";

export function useReducedMotion() {
  const prefersReduced = ref(false);
  let mq: MediaQueryList | null = null;

  const update = () => {
    prefersReduced.value = mq ? mq.matches : false;
  };

  onMounted(() => {
    if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
      mq = window.matchMedia("(prefers-reduced-motion: reduce)");
      update();
      mq.addEventListener?.("change", update);
    }
  });

  onBeforeUnmount(() => {
    mq?.removeEventListener?.("change", update);
    mq = null;
  });

  return prefersReduced;
}
