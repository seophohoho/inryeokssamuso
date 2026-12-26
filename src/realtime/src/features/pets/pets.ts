import { COMPASS, advance, facingOf, footSpeed, ridden, rideSpeed, touches, type Room, type Spot } from "../../../../shared/logic/room.js";
import type { Pet as PetData } from "../../../../shared/types/contracts.js";
import { drinkBoosts, realtimeConfig } from "../../config.js";
import { WalkingPet, type Player } from "../world/state.js";

const GAP = { foot: 22, ride: 46 };
const SIDE = { foot: 14, ride: 22 };
const LAG_MS = 150;
const HALF = 4;
const VEER = 12;
const STILL = 0.01;
const SLACK = 8;
const HURRY = 1.25;
const DASH = 1.8;
const MEASURED_MS = 100;
const PROBE = 4;

interface Mark extends Spot {
  path: Spot;
  time: number;
  far: number;
  speed: number;
}

const between = (a: number, b: number, part: number) => a + (b - a) * part;

export function speedOf(player: Player, at: number) {
  const onFoot = footSpeed(player.run ? realtimeConfig.run_speed_px_per_s : realtimeConfig.move_speed_px_per_s, player, at, drinkBoosts);
  return rideSpeed(ridden(player.outfit), realtimeConfig.ride_speeds_px_per_s, onFoot);
}

function reach(room: Room, { x, y }: Spot, [right, down]: readonly [number, number], far: number): Spot {
  const size = Math.hypot(right + down, down - right);
  let at = { x, y, half: HALF };
  for (let i = 0; i < far; i++) {
    const next = advance(room, at, (right + down) / size, (down - right) / size);
    if (Math.hypot(next.x - x, next.y - y) < i) break;
    at = next;
  }
  return { x: at.x, y: at.y };
}

export function sideOf(heading: string): readonly [number, number] {
  const [right, down] = COMPASS[heading]!;
  return right > 0 || (!right && down < 0) ? [-down, right] : [down, -right];
}

export const beside = (room: Room, spot: Spot, heading: string, far: number) => reach(room, spot, sideOf(heading), far);

export function behind(room: Room, { x, y, direction }: Spot & { direction: string }, far: number) {
  const [right, down] = COMPASS[direction]!;
  return reach(room, { x, y }, [-right, -down], far);
}

function isOpen(room: Room, from: Spot, to: Spot) {
  const steps = Math.ceil(Math.hypot(to.x - from.x, to.y - from.y) / PROBE);
  for (let i = 1; i < steps; i++) {
    const at = { x: between(from.x, to.x, i / steps), y: between(from.y, to.y, i / steps), half: HALF };
    if (!room.grounded(at.x, at.y) || room.solids.some((box) => touches(at, box, -1))) return false;
  }
  return true;
}

export class Leash {
  readonly pet = new WalkingPet();
  private trail: Mark[];
  private far = 0;
  private walkedAt: number;

  constructor(private room: Room, private player: Player, data: PetData, now: number) {
    const { x, y, direction } = player;
    const back = behind(room, player, GAP.foot);
    const start = beside(room, back, direction, SIDE.foot);
    this.trail = [
      { ...back, path: start, time: 0, far: 0, speed: 0 },
      { x, y, path: beside(room, player, direction, SIDE.foot), time: player.moved_at, far: Math.hypot(x - back.x, y - back.y), speed: this.pace() },
    ];
    this.walkedAt = now;
    this.name(data);
    this.pet.assign({ ...start, vx: 0, vy: 0, direction, moved_at: now });
  }

  get marks() {
    return this.trail.length;
  }

  name({ pet_key, nickname }: PetData) {
    this.pet.pet_key = pet_key;
    this.pet.nickname = nickname ?? "";
  }

  follow() {
    const { player, trail } = this;
    const last = trail.at(-1)!;
    const { x, y, moved_at: time } = player;
    const moved = Math.hypot(x - last.x, y - last.y);
    const ms = time - last.time;
    let speed = this.pace();
    if (moved < STILL && !ms && !speed === !last.speed) return;
    if (last.speed && speed && ms >= MEASURED_MS) speed = Math.min(speed, (moved * 1000) / ms);
    if (moved < STILL && trail.at(-2)!.far === last.far) trail.pop();
    trail.push({ x, y, path: moved < STILL ? last.path : this.route(last), time, far: last.far + moved, speed });
  }

  walk(now: number) {
    const { trail } = this;
    const at = now - LAG_MS;
    const seconds = (now - this.walkedAt) / 1000;
    this.walkedAt = now;
    if (seconds <= 0) return;
    const led = this.led(at);
    const left = Math.min(led.far - (ridden(this.player.outfit) ? GAP.ride : GAP.foot), trail.at(-1)!.far) - this.far;
    const pace = Math.max(led.speed, realtimeConfig.move_speed_px_per_s);
    const speed = left > pace * HURRY * seconds ? pace * HURRY : left > -SLACK && led.speed ? led.speed : Math.max(0, left) / seconds;
    this.advance(left > STILL ? left : 0, pace, seconds);
    while (trail.length > 2 && trail[1]!.far <= this.far && trail[1]!.time <= at) trail.shift();
    const { from, to, length, stretch } = this.leg();
    const part = length ? Math.min(1, (this.far - from.far) / length) : 1;
    const pull = length ? Math.min(speed, (pace * DASH) / stretch) / length : 0;
    const [a, b] = [from.path, to.path];
    this.tell({ x: between(a.x, b.x, part), y: between(a.y, b.y, part) }, (b.x - a.x) * pull, (b.y - a.y) * pull, now);
  }

  private leg() {
    const { trail } = this;
    const next = Math.max(1, trail.findIndex(({ far }) => far > this.far));
    const [from, to] = [trail[next - 1]!, trail[next]!];
    const length = to.far - from.far;
    const stretch = length ? Math.max(1, Math.hypot(to.path.x - from.path.x, to.path.y - from.path.y) / length) : 1;
    return { from, to, length, stretch };
  }

  private advance(left: number, pace: number, seconds: number) {
    while (left > 0 && seconds > 0) {
      const { to, stretch } = this.leg();
      const rate = Math.min(pace * HURRY, (pace * DASH) / stretch);
      const rest = to.far - this.far;
      const step = Math.min(left, rate * seconds, rest > 0 ? rest : left);
      this.far = step === rest ? to.far : this.far + step;
      left -= step;
      seconds -= step / rate;
    }
  }

  private route(last: Mark): Spot {
    const { room, player, trail } = this;
    const { x, y } = player;
    const path = beside(room, player, player.heading, ridden(player.outfit) ? SIDE.ride : SIDE.foot);
    if (isOpen(room, last.path, path)) return path;
    if ((trail.at(-2)?.far ?? 0) >= this.far && !isOpen(room, last.path, { x, y })) last.path = { x: last.x, y: last.y };
    return { x, y };
  }

  private pace() {
    return this.player.moving ? speedOf(this.player, this.player.moved_at) : 0;
  }

  private led(at: number) {
    const { trail } = this;
    const next = trail.findIndex(({ time }) => time > at);
    if (next < 0) {
      const { far, speed, time } = trail.at(-1)!;
      return { far: far + (speed * (at - time)) / 1000, speed };
    }
    const to = trail[next]!;
    const from = trail[next - 1] ?? to;
    const ms = to.time - from.time;
    if (!ms) return { far: from.far, speed: 0 };
    return { far: between(from.far, to.far, (at - from.time) / ms), speed: ((to.far - from.far) * 1000) / ms };
  }

  private tell({ x, y }: Spot, vx: number, vy: number, now: number) {
    const { pet } = this;
    const isMoving = Math.hypot(vx, vy) > 0;
    const isSame = isMoving === Math.hypot(pet.vx, pet.vy) > 0 && Math.hypot(vx - pet.vx, vy - pet.vy) < VEER;
    if (isSame && (!isMoving || now - pet.moved_at < realtimeConfig.report_repeat_ms)) return;
    pet.assign({ x, y, vx, vy, moved_at: now });
    if (isMoving) pet.direction = facingOf(vx, vy);
  }
}
