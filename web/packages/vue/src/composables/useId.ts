import { getCurrentInstance, useId as vueUseId } from "vue";

let counter = 0;

export function useZgyId(prefix = "zgy"): string {
  if (getCurrentInstance() && typeof vueUseId === "function") {
    return `${prefix}-${vueUseId()}`;
  }
  counter += 1;
  return `${prefix}-${counter}`;
}
