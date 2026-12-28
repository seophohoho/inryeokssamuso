import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { matchMaker } from "@colyseus/core";
import { Client, type Room } from "@colyseus/sdk";
import { SignJWT } from "jose";
import { buildRoom, touches, type RoomsFile } from "../../shared/logic/room.js";
import type { ActiveDrink, Pet } from "../../shared/types/contracts.js";

export interface Call {
  method: string;
  path: string;
  key: string | undefined;
  body: any;
  answered?: boolean;
}

export const calls: Call[] = [];
export const failing = new Set<string>();
export const slow = new Map<string, number>();
export const refusing = new Map<string, { code: string; message: string }>();
export const outfit = { hair: null, hair_color: null, hat: null, glasses: null, top: "hoodie_01", bottom: "jeans_01", shoes: null, laptop: "basic" };
export const drunk = { active_drink: { drink_key: null, until: null } as ActiveDrink };
export const kept = { pet: null as Pet | null };
export const renamed = { nickname: "처음 이름" };
export const newOutfit: Record<string, string | boolean | null> = { ...outfit, hat: "cap_01", laptop: "baekbook" };

const fake = createServer(async (request, response) => {
  let raw = "";
  for await (const chunk of request) raw += chunk;
  const path = request.url!.replace("/internal/v1", "");
  const call: Call = { method: request.method!, path, key: request.headers["x-internal-key"] as string | undefined, body: raw ? JSON.parse(raw) : null };
  calls.push(call);
  const kind = `${call.method} /${path.split("/")[1]}`;
  await sleep(slow.get(kind) ?? 0);
  call.answered = true;
  response.setHeader("Content-Type", "application/json");
  if (failing.has(kind)) {
    response.statusCode = 500;
    return response.end(JSON.stringify({ data: null, error: { code: "BOOM", message: "" }, meta: {} }));
  }
  if (refusing.has(kind)) {
    response.statusCode = 409;
    return response.end(JSON.stringify({ data: null, error: refusing.get(kind), meta: {} }));
  }
  const now = new Date().toISOString();
  const data = {
    "PUT /positions": () => ({ saved_count: call.body.positions.length, failed: [] }),
    "GET /characters": () => ({ avatar_key: "cat_02", skin_color: "#3a2b1c", outfit: newOutfit, updated_at: now, ...renamed, ...drunk, ...kept }),
    "POST /chat-messages": () => ({ id: randomUUID() }),
    "POST /popularity-votes": () => ({ popularity: 4 }),
    "POST /study-sessions": () => ({ id: randomUUID(), started_at: now }),
    "PATCH /study-sessions": () => ({ id: path.split("/")[2], started_at: now, ended_at: now, minutes: 1, earned_points: 1, bonus_points: 0, points: 11 }),
  }[kind]!();
  response.end(JSON.stringify({ data, error: null, meta: {} }));
});

await new Promise<void>((resolve) => fake.listen(0, "127.0.0.1", resolve));
export const outside = { status: 200, current: { temperature_2m: -1.6, weather_code: 73 } as Record<string, unknown> | undefined, asked: [] as string[] };
const sky = createServer((request, response) => {
  outside.asked.push(request.url!);
  response.statusCode = outside.status;
  response.end(JSON.stringify({ current: outside.current }));
});
await new Promise<void>((resolve) => sky.listen(0, "127.0.0.1", resolve));
process.env.WEATHER_URL = `http://127.0.0.1:${(sky.address() as AddressInfo).port}/v1/forecast`;
process.env.DJANGO_INTERNAL_URL = `http://127.0.0.1:${(fake.address() as AddressInfo).port}`;
process.env.INTERNAL_API_KEY = "test-internal-key";
process.env.REALTIME_TICKET_SECRET = "test-ticket-secret-0123456789abcdef";

const { startServer } = await import("../src/server.js");
export const { drinksConfig, realtimeConfig } = await import("../src/config.js");
export const { judge } = await import("../src/features/movement/movement.js");
export const { Leash, behind, beside: standBeside } = await import("../src/features/pets/pets.js");
export const { Outfit, Player: PlayerState } = await import("../src/features/world/state.js");
export const { watchWeather } = await import("../src/features/weather/weather.js");
export const { startMetrics } = await import("../src/features/metrics/metrics.js");
export const { forgetPositions, recallPosition } = await import("../src/features/movement/positions.js");
const rooms: RoomsFile = JSON.parse(readFileSync(new URL("../../shared/config/rooms.json", import.meta.url), "utf8"));
const PORT = Number(process.env.TEST_PORT || 2599);
const server = await startServer(PORT);
const joined = new Set<Room>();

export function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function until(check: () => unknown, timeout = 3000) {
  const end = Date.now() + timeout;
  while (!check()) {
    if (Date.now() > end) throw new Error(`시간 초과: ${check}`);
    await sleep(10);
  }
}

export async function channelList(): Promise<{ channel_no: number; room_id: string; user_count: number; capacity: number }[]> {
  const response = await fetch(`http://127.0.0.1:${PORT}/channels`);
  return ((await response.json()) as any).data.items;
}

export function sdk() {
  return new Client(`ws://127.0.0.1:${PORT}`);
}

export async function ticket(userId: string, position: object | null = null, claims: { expires?: string; secret?: string; active_drink?: ActiveDrink; pet?: Pet | null } = {}) {
  return new SignJWT({ nickname: `n-${userId.slice(0, 8)}`, avatar_key: "cat_01", skin_color: "#dea57c", outfit, position, active_drink: claims.active_drink ?? { drink_key: null, until: null }, pet: claims.pet ?? null })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(userId)
    .setIssuedAt()
    .setExpirationTime(claims.expires ?? "60s")
    .sign(new TextEncoder().encode(claims.secret ?? process.env.REALTIME_TICKET_SECRET));
}

export interface Player {
  userId: string;
  room: Room<any, any>;
  inbox: { type: string; message: any }[];
  left: number[];
  map: (key?: string) => any;
  me: () => any;
  got: (type: string) => Promise<any>;
}

export interface Spot {
  map_key: string;
  x: number;
  y: number;
  direction: string;
}

export async function join({ userId = randomUUID() as string, channel = 1, position = null as Spot | null, active_drink = undefined as ActiveDrink | undefined, pet = null as Pet | null, tab_id = undefined as string | undefined, resume = false } = {}): Promise<Player> {
  const { room_id } = (await channelList()).find((item) => item.channel_no === channel)!;
  const room = await sdk().joinById<any>(room_id, { ticket: await ticket(userId, position, { active_drink, pet }), tab_id, resume });
  room.reconnection.enabled = false;
  const player: Player = {
    userId,
    room,
    inbox: [],
    left: [],
    map: (key = "guild_hall_example") => room.state.maps?.get(key),
    me: () => [...(room.state.maps?.values() ?? [])].map((map: any) => map.players.get(userId)).find(Boolean),
    got: async (type) => {
      await until(() => player.inbox.some((entry) => entry.type === type));
      const [entry] = player.inbox.splice(player.inbox.findIndex((each) => each.type === type), 1);
      return entry!.message;
    },
  };
  room.onMessage("*", (type, message) => player.inbox.push({ type: String(type), message }));
  room.onLeave((code) => player.left.push(code));
  joined.add(room);
  await until(() => player.me());
  return player;
}

export function beside(seatId: string, mapKey = "reading_room", half = rooms.half, gap = -1): Spot {
  const room = buildRoom(rooms, mapKey);
  const chair = room.layers.flatMap(({ things }) => things).find((thing) => thing.seats.some((seat) => seat.id === seatId))!;
  const [x0, y0, x1, y1] = chair.boxes[0]!;
  const near = chair.piece.near ?? 0;
  const reach = half + near;
  for (let x = Math.floor(x0 - reach); x <= x1 + reach; x++) {
    for (let y = Math.floor(y0 - reach); y <= y1 + reach; y++) {
      const at = { x, y, half };
      const free = room.grounded(x, y) && !room.solids.some((box) => touches(at, box));
      if (free && touches(at, chair.boxes[0]!, near + gap)) return { map_key: mapKey, x, y, direction: "S" };
    }
  }
  throw new Error(`좌석 ${seatId} 옆에 설 곳이 없다`);
}

export function onServer(player: Player) {
  const { state } = matchMaker.getLocalRoomById(player.room.roomId) as any;
  return [...state.maps.values()].map((map: any) => map.players.get(player.userId)).find(Boolean);
}

export function endSwap(player: Player) {
  const { members } = matchMaker.getLocalRoomById(player.room.roomId) as any;
  delete members.get(player.room.sessionId).pace.swap;
}

function serverSide(player: Player) {
  return matchMaker.getLocalRoomById(player.room.roomId).clients.getById(player.room.sessionId)!.ref as any;
}

export function cutNetwork(player: Player) {
  serverSide(player).terminate();
}

export function closeTab(player: Player) {
  serverSide(player).close(1001);
}

export async function comeBack(token: string, userId: string) {
  const room = await sdk().reconnect<any>(token);
  room.reconnection.enabled = false;
  const inbox: Player["inbox"] = [];
  room.onMessage("*", (type, message) => inbox.push({ type: String(type), message }));
  joined.add(room);
  await until(() => room.state.maps);
  return { room, inbox, me: () => [...(room.state.maps?.values() ?? [])].map((map: any) => map.players.get(userId)).find(Boolean) };
}

export async function leaveAll() {
  await Promise.all([...joined].map((room) => (room.connection.isOpen ? room.leave() : undefined)));
  joined.clear();
  for (const { roomId } of await matchMaker.query({})) (matchMaker.getLocalRoomById(roomId) as any)._rejectPendingReconnections("test");
  failing.clear();
  slow.clear();
  refusing.clear();
  drunk.active_drink = { drink_key: null, until: null };
  kept.pet = null;
  delete newOutfit.vehicle;
  delete newOutfit.vehicle_color;
  delete newOutfit.riding;
  await until(async () => true);
  for (let i = 0; i < 100 && (await channelList()).some((item) => item.user_count); i++) await sleep(20);
  calls.length = 0;
}

export function stopServer() {
  return server.gracefullyShutdown(false);
}

export async function shutdown() {
  await stopServer().catch(() => {});
  for (const each of [fake, sky]) {
    each.closeAllConnections();
    each.close();
  }
}
