import { createRouter, defineRoom, defineServer, matchMaker } from "@colyseus/core";
import { WebSocketTransport } from "@colyseus/ws-transport";
import { realtimeConfig } from "./config.js";
import { channels, openChannels } from "./features/channels/channels.js";
import { health } from "./features/health/health.js";
import { savePositions } from "./features/movement/positions.js";
import { watchWeather } from "./features/weather/weather.js";
import { WorldRoom } from "./features/world/WorldRoom.js";

export async function startServer(port: number) {
  const server = defineServer({
    transport: new WebSocketTransport(),
    rooms: { [realtimeConfig.room_name]: defineRoom(WorldRoom) },
    routes: createRouter({ health, channels }),
  });
  matchMaker.controller.exposedMethods = ["joinById", "reconnect"];
  await server.listen(port);
  await openChannels();
  const saving = setInterval(() => void savePositions(), realtimeConfig.position_save_interval_ms);
  const stopWeather = watchWeather();
  server.onShutdown(async () => {
    clearInterval(saving);
    stopWeather();
    await savePositions();
  });
  return server;
}
