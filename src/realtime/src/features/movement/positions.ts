import type { Position, PositionRecord } from "../../../../shared/types/contracts.js";
import { callDjango } from "../../shared/djangoClient.js";

const latest = new Map<string, PositionRecord>();
const unsaved = new Set<string>();

export const recallPosition = (userId: string): PositionRecord | undefined => latest.get(userId);

export function rememberPosition(userId: string, position: Position) {
  latest.set(userId, { ...position, user_id: userId, updated_at: new Date().toISOString() });
  unsaved.add(userId);
}

export async function savePositions(userIds: Iterable<string> = unsaved) {
  const records = [...userIds].filter((id) => unsaved.has(id)).map((id) => latest.get(id)!);
  if (!records.length) return;
  try {
    await callDjango("PUT", "/positions", { positions: records });
    for (const record of records) if (latest.get(record.user_id) === record) unsaved.delete(record.user_id);
  } catch (error) {
    console.error("위치 저장 실패", records.length, error);
  }
}
