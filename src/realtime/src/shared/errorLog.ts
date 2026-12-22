import { appendFileSync } from "node:fs";
import { join } from "node:path";
import { inspect } from "node:util";
import type { ErrorLogLine } from "../../../shared/types/contracts.js";

export function recordError(message: string, error: unknown, userId: string | null = null) {
  console.error(message, error);
  writeError(message, error, userId);
}

export function writeError(message: string, error: unknown, userId: string | null = null) {
  const folder = process.env.ERROR_LOG_DIR;
  if (!folder) return;
  const occurredAt = new Date().toISOString();
  const line: ErrorLogLine = {
    occurred_at: occurredAt,
    service: "REALTIME",
    user_id: userId,
    message,
    cause: error instanceof Error ? `${error.name}: ${error.message}` : String(error),
    detail: inspect(error),
  };
  try {
    appendFileSync(join(folder, `realtime-${occurredAt.slice(0, 10)}.jsonl`), `${JSON.stringify(line)}\n`);
  } catch (failure) {
    console.error("오류 기록을 파일에 적지 못했습니다.", failure);
  }
}
