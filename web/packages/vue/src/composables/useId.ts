let counter = 0;

export function useZgyId(prefix = "zgy"): string {
  counter += 1;
  return `${prefix}-${counter}`;
}
