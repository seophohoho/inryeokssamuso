import { createEndpoint, matchMaker } from "@colyseus/core";
import { realtimeConfig } from "../../config.js";

export async function openChannels() {
  for (let channel_no = 1; channel_no <= realtimeConfig.channel_count; channel_no++) {
    await matchMaker.createRoom(realtimeConfig.room_name, { channel_no });
  }
}

export async function listChannels() {
  const rooms = await matchMaker.query({ name: realtimeConfig.room_name });
  return rooms
    .map((room) => ({
      channel_no: room.metadata.channel_no as number,
      room_id: room.roomId,
      user_count: room.clients,
      capacity: room.maxClients,
    }))
    .sort((a, b) => a.channel_no - b.channel_no);
}

export const channels = createEndpoint("/channels", { method: "GET" }, async () => {
  return { data: { items: await listChannels() }, error: null, meta: {} };
});
