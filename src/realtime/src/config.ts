import { readFileSync } from "node:fs";
import type { RealtimeConfig } from "../../shared/types/contracts.js";

export const realtimeConfig: RealtimeConfig = JSON.parse(
  readFileSync(new URL("../../shared/config/realtime.json", import.meta.url), "utf8"),
);
