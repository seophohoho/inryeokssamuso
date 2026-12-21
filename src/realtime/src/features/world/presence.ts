const online = new Map<string, () => void>();

export function takeOver(userId: string, evict: () => void) {
  online.get(userId)?.();
  online.set(userId, evict);
}

export function forget(userId: string) {
  online.delete(userId);
}
