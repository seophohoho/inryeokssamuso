import { MAX_STEP_MS, compass, stride, type Walker } from "../../../../shared/logic/room.js";
import type { Direction, MoveInput } from "../../../../shared/types/contracts.js";
import { realtimeConfig, roomsFile } from "../../config.js";
import { maps } from "../world/maps.js";
import type { Member } from "../world/member.js";
import { rememberPosition } from "./positions.js";

const FLAGS = ["up", "down", "left", "right", "run"] as const;

export function readInput(message: unknown): MoveInput | null {
  const input = message as MoveInput | null;
  if (!input || !Number.isInteger(input.seq) || input.seq < 0 || input.seq > 0xffffffff) return null;
  return FLAGS.every((flag) => typeof input[flag] === "boolean") ? input : null;
}

export function remember({ userId, mapKey, player }: Member) {
  rememberPosition(userId, { map_key: mapKey, x: player.x, y: player.y, direction: player.direction as Direction });
}

export function step(member: Member, now: number, ms: number) {
  const { player, input, sitting } = member;
  const live = input && !sitting && now - member.inputAt < realtimeConfig.input_timeout_ms ? input : null;
  const x = live ? Number(live.right) - Number(live.left) : 0;
  const y = live ? Number(live.down) - Number(live.up) : 0;
  if (!x && !y) {
    player.moving = false;
    return;
  }
  const speed = live!.run ? realtimeConfig.run_speed_px_per_s : realtimeConfig.move_speed_px_per_s;
  const room = maps.get(member.mapKey)!;
  let at: Walker = { x: player.x, y: player.y, half: roomsFile.half };
  for (let left = ms; left > 0; left -= MAX_STEP_MS) at = stride(room, at, x, y, speed, left);
  const direction = compass(x, y);
  const changed = at.x !== player.x || at.y !== player.y || direction !== player.direction;
  player.x = at.x;
  player.y = at.y;
  player.direction = direction;
  player.moving = true;
  if (changed) remember(member);
}

export function doorTo(member: Member, mapKey: string) {
  return maps
    .get(member.mapKey)!
    .layers.flatMap((layer) => layer.things)
    .find((thing) => thing.trip?.room === mapKey)?.trip;
}
