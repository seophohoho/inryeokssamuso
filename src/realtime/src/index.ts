import { createRouter, defineRoom, defineServer } from "@colyseus/core";
import { WebSocketTransport } from "@colyseus/ws-transport";
import { realtimeConfig } from "./config.js";
import { health } from "./features/health/health.js";
import { WorldRoom } from "./features/world/WorldRoom.js";

const server = defineServer({
  transport: new WebSocketTransport(),
  rooms: { [realtimeConfig.room_name]: defineRoom(WorldRoom) },
  routes: createRouter({ health }),
});

await server.listen(Number(process.env.PORT ?? 2567));
