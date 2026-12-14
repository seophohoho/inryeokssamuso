import { Room } from "@colyseus/core";
import { realtimeConfig } from "../../config.js";

export class WorldRoom extends Room {
  maxClients = realtimeConfig.channel_capacity;
  patchRate = realtimeConfig.patch_rate_ms;
}
