const modalStack: symbol[] = [];

export function pushModal(id: symbol): void {
  if (!modalStack.includes(id)) modalStack.push(id);
}

export function popModal(id: symbol): void {
  const idx = modalStack.indexOf(id);
  if (idx >= 0) modalStack.splice(idx, 1);
}

export function isTopModal(id: symbol): boolean {
  return modalStack.length > 0 && modalStack[modalStack.length - 1] === id;
}
