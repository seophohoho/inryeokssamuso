import { COMPASS, bodyHalf, footSpeed, ridden, rideSpeed, sinks, type Room, type Sip, type Spot } from "../../../../shared/logic/room.js";
import type { Direction, MoveReport } from "../../../../shared/types/contracts.js";
import { drinkBoosts, realtimeConfig, roomsFile } from "../../config.js";
import { maps } from "../world/maps.js";
import type { Member } from "../world/member.js";
import type { Player } from "../world/state.js";
import { rememberPosition } from "./positions.js";

const AHEAD_MS = 200;
const SWAP_MS = 300;
const SPARE_PX = 32;
const SPARE_PX_PER_S = 16;
const EDGE = 3;
const AROUND = [[0, 0], [EDGE, 0], [-EDGE, 0], [0, EDGE], [0, -EDGE]];
const SIZES = { foot: roomsFile.half, ride: realtimeConfig.ride_half_px, slim: realtimeConfig.ride_slim_vehicles, mid: realtimeConfig.ride_mid_half_px, mids: realtimeConfig.ride_mid_vehicles };

export interface Pace {
  at: number;
  moving: boolean;
  run: boolean;
  spare: number;
  swap?: { from: string | null; until: number };
}

export const rested = (): Pace => ({ at: 0, moving: false, run: false, spare: SPARE_PX });

const mounts = ({ at, swap }: Pace, vehicle: string | null) => (swap && at < swap.until ? [vehicle, swap.from] : [vehicle]);

export const halfOf = (player: Player) => bodyHalf(ridden(player.outfit), SIZES);

const isDirection = (value: unknown): value is Direction => typeof value === "string" && Object.hasOwn(COMPASS, value);

export function readReport(message: unknown): MoveReport | null {
  const report = message as MoveReport | null;
  if (!report || !Number.isInteger(report.epoch) || report.epoch < 0) return null;
  if (![report.x, report.y, report.sent_at].every((value) => Number.isFinite(value))) return null;
  if (!isDirection(report.direction) || !isDirection(report.heading)) return null;
  return typeof report.moving === "boolean" && typeof report.run === "boolean" ? report : null;
}

function clear(room: Room, from: Spot, to: Spot, half: number) {
  const reach = Math.max(Math.abs(to.x - from.x), Math.abs(to.y - from.y)) / 2 + half;
  const start = { x: from.x, y: from.y, half };
  const walls = room.solidsNear((from.x + to.x) / 2, (from.y + to.y) / 2, reach);
  const steps = Math.max(1, Math.ceil(Math.hypot(to.x - from.x, to.y - from.y) / half));
  for (let i = 1; i <= steps; i++) {
    const at = { x: from.x + ((to.x - from.x) * i) / steps, y: from.y + ((to.y - from.y) * i) / steps, half };
    if (!AROUND.some(([x, y]) => room.grounded(at.x + x, at.y + y))) return false;
    if (sinks(start, at, walls)) return false;
  }
  return true;
}

export function judge(room: Room, from: Spot, pace: Pace, report: MoveReport, now: number, vehicle: string | null = null, half = roomsFile.half, sip?: Sip): Pace | null {
  const at = Math.min(Math.max(report.sent_at, pace.at, now - realtimeConfig.report_timeout_ms), now + AHEAD_MS);
  const elapsed = Math.min(at - pace.at, realtimeConfig.report_timeout_ms) / 1000;
  const onFoot = footSpeed(pace.run ? realtimeConfig.run_speed_px_per_s : realtimeConfig.move_speed_px_per_s, sip, pace.at, drinkBoosts);
  const speed = Math.max(...mounts(pace, vehicle).map((each) => rideSpeed(each, realtimeConfig.ride_speeds_px_per_s, onFoot)));
  const reach = pace.moving ? speed * elapsed : 0;
  const spare = Math.min(SPARE_PX, pace.spare + SPARE_PX_PER_S * elapsed);
  const far = Math.hypot(report.x - from.x, report.y - from.y);
  if (far > reach + spare || !clear(room, from, report, half)) return null;
  return { ...pace, at, moving: report.moving, run: report.run, spare: Math.min(SPARE_PX, reach + spare - far) };
}

export function remember({ userId, mapKey, player }: Member) {
  rememberPosition(userId, { map_key: mapKey, x: player.x, y: player.y, direction: player.direction as Direction });
}

function settle(player: Player, now: number) {
  if (!player.moving) return;
  player.moving = false;
  player.moved_at = Math.max(player.moved_at, now);
}

export function halt(member: Member, now: number) {
  member.pace = { ...member.pace, moving: false };
  settle(member.player, now);
}

export function swapMount(member: Member, from: string | null, now: number) {
  member.pace = { ...member.pace, swap: { from, until: now + SWAP_MS } };
}

export function rest(member: Member, now: number) {
  if (now - member.reportedAt >= realtimeConfig.report_timeout_ms) settle(member.player, now);
}

export function move(member: Member, message: unknown, now: number) {
  const report = readReport(message);
  const { player } = member;
  if (!report || report.epoch !== player.epoch || member.sitting) return;
  const vehicle = ridden(player.outfit);
  const half = Math.min(...mounts(member.pace, vehicle).map((each) => bodyHalf(each, SIZES)));
  const pace = judge(maps.get(member.mapKey)!, player, member.pace, report, now, vehicle, half, player);
  if (!pace) {
    halt(member, now);
    player.epoch += 1;
    return;
  }
  const changed = report.x !== player.x || report.y !== player.y || report.direction !== player.direction;
  player.x = report.x;
  player.y = report.y;
  player.direction = report.direction;
  player.heading = report.heading;
  player.moving = report.moving;
  player.run = report.run;
  player.moved_at = Math.max(player.moved_at, pace.at);
  member.pace = pace;
  member.reportedAt = now;
  if (changed) remember(member);
}

export function doorTo(member: Member, mapKey: string) {
  return maps
    .get(member.mapKey)!
    .layers.flatMap((layer) => layer.things)
    .find((thing) => thing.trip?.room === mapKey)?.trip;
}
