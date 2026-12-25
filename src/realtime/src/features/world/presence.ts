interface Presence {
  evict: () => void;
  tell: (type: string, message: unknown) => void;
}

const online = new Map<string, Presence>();

export function takeOver(userId: string, presence: Presence) {
  online.get(userId)?.evict();
  online.set(userId, presence);
}

export function forget(userId: string) {
  online.delete(userId);
}

export function tellOnline(userId: string, type: string, message: unknown) {
  online.get(userId)?.tell(type, message);
}
