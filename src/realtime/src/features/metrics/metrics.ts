import { createServer } from "node:http";
import { recordError } from "../../shared/errorLog.js";
import { listChannels } from "../channels/channels.js";

async function metricsText() {
  const channels = await listChannels();
  const lines = (name: string, value: (channel: (typeof channels)[number]) => number) => [
    `# TYPE ${name} gauge`,
    ...channels.map((channel) => `${name}{channel="${channel.channel_no}"} ${value(channel)}`),
  ];
  return [
    ...lines("game_channel_users", (channel) => channel.user_count),
    ...lines("game_channel_capacity", (channel) => channel.capacity),
    "",
  ].join("\n");
}

export async function startMetrics(port: number) {
  const server = createServer(async (_request, response) => {
    try {
      const body = await metricsText();
      response.writeHead(200, { "Content-Type": "text/plain; version=0.0.4; charset=utf-8" }).end(body);
    } catch (error) {
      recordError("측정값을 만들지 못했습니다.", error);
      response.writeHead(500).end();
    }
  });
  await new Promise<void>((resolve, reject) => server.once("error", reject).listen(port, resolve));
  server.unref();
  return server;
}
