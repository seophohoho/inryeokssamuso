interface Presence {
  tabId: unknown;
  evict: () => void;
  tell: (type: string, message: unknown) => void;
}

const online = new Map<string, Presence>();

export function takeOver(userId: string, presence: Presence) {
  online.get(userId)?.evict();
  online.set(userId, presence);
}

export function isElsewhere(userId: string, tabId: unknown) {
  const now = online.get(userId);
  return now !== undefined && now.tabId !== tabId;
}

export function forget(userId: string) {
  online.delete(userId);
}

export function tellOnline(userId: string, type: string, message: unknown) {
  online.get(userId)?.tell(type, message);
}
