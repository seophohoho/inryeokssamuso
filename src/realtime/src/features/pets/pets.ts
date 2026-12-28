import { COMPASS, MAX_STEP_MS, advance, facingOf, footSpeed, stride, touches, type Room, type Spot } from "../../../../shared/logic/room.js";
import type { Pet as PetData } from "../../../../shared/types/contracts.js";
import { drinkBoosts, realtimeConfig, roomsFile } from "../../config.js";
import { WalkingPet, type Player } from "../world/state.js";

const GAP = 22;
const SIDE = 14;
const GUESS_MS = realtimeConfig.report_repeat_ms * 2;
const HALF = 4;
const VEER = 12;
const STILL = 0.01;
const SLACK = 8;
const HURRY = 1.25;
const PROBE = 4;

interface Mark extends Spot {
  heading: string;
  time: number;
  path: Spot;
}

interface Pull {
  path: Spot;
  vx: number;
  vy: number;
}

const between = (a: number, b: number, part: number) => a + (b - a) * part;
const apart = (a: Spot, b: Spot) => Math.hypot(b.x - a.x, b.y - a.y);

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
  for (let i = 1; i <= steps; i++) {
    const at = { x: between(from.x, to.x, i / steps), y: between(from.y, to.y, i / steps), half: HALF };
    if (!room.grounded(at.x, at.y) || room.solidsNear(at.x, at.y, at.half).some((box) => touches(at, box, -1))) return false;
  }
  return true;
}

export class Leash {
  readonly pet = new WalkingPet();
  private at: Spot = { x: 0, y: 0 };
  private trail: Spot[] = [];
  private last!: Mark;
  private walkedAt = 0;

  constructor(private room: Room, private player: Player, data: PetData, now: number) {
    this.name(data);
    this.land(now);
  }

  get marks() {
    return this.trail.length;
  }

  name({ pet_key, nickname }: PetData) {
    this.pet.pet_key = pet_key;
    this.pet.nickname = nickname ?? "";
  }

  carry(isCarried: boolean, now: number) {
    if (isCarried === this.pet.carried) return;
    if (isCarried) this.pet.assign({ vx: 0, vy: 0, moved_at: now, carried: true });
    else this.land(now);
  }

  follow() {
    if (this.pet.carried) return;
    const { player, last } = this;
    const { x, y, heading, moving, moved_at: time } = player;
    if (apart(last, player) < STILL && (!moving || heading === last.heading)) {
      last.time = time;
      return;
    }
    this.trail.push(...this.route());
    this.last = { x, y, heading, time, path: this.trail.at(-1)! };
  }

  walk(now: number) {
    if (this.pet.carried) return;
    const seconds = (now - this.walkedAt) / 1000;
    this.walkedAt = now;
    if (seconds <= 0) return;
    const { pet, player } = this;
    const { path, vx, vy } = this.pull(now);
    const rope = this.tighten(path);
    const slack = rope.reduce((sum, to, i) => sum + apart(rope[i - 1] ?? this.at, to), -GAP);
    const hurry = Math.max(this.pace(), realtimeConfig.move_speed_px_per_s) * HURRY;
    const step = Math.min(Math.max(slack, 0), hurry * seconds);
    const from = rope.at(-2) ?? this.at;
    const taut = apart(from, path);
    const led = taut > STILL ? Math.max(0, ((path.x - from.x) * vx + (path.y - from.y) * vy) / taut) : 0;
    this.advance(rope, step);
    const isLed = slack > (Math.hypot(pet.vx, pet.vy) > 0 ? -SLACK : STILL);
    const speed = slack - step > STILL ? Math.min(hurry, led + (slack - step) / seconds) : isLed ? led : 0;
    const [to] = rope;
    const left = apart(this.at, to!);
    const pull = left > STILL ? speed / left : 0;
    const way = rope.length > 1 && pull ? facingOf(to!.x - this.at.x, to!.y - this.at.y) : player.moving ? player.heading : pet.direction;
    this.tell(this.at, (to!.x - this.at.x) * pull, (to!.y - this.at.y) * pull, way, now);
  }

  private pull(at: number): Pull {
    const { room, player, last } = this;
    const speed = this.pace();
    if (!speed) return { path: last.path, vx: 0, vy: 0 };
    const way = COMPASS[player.heading]!;
    const since = at - last.time;
    let to = { x: last.x, y: last.y, half: roomsFile.half };
    for (let left = Math.min(since, GUESS_MS); left > 0; left -= MAX_STEP_MS) to = stride(room, to, ...way, speed, left);
    const path = { x: last.path.x + to.x - last.x, y: last.path.y + to.y - last.y };
    if (!isOpen(room, last.path, path)) return { path: last.path, vx: 0, vy: 0 };
    if (since > GUESS_MS) return { path, vx: 0, vy: 0 };
    const next = stride(room, to, ...way, speed, MAX_STEP_MS);
    return { path, vx: ((next.x - to.x) * 1000) / MAX_STEP_MS, vy: ((next.y - to.y) * 1000) / MAX_STEP_MS };
  }

  private tighten(end: Spot) {
    const { room, trail } = this;
    const rope = end === trail.at(-1) ? [...trail] : [...trail, end];
    let next = rope.length - 1;
    while (next > 0 && !isOpen(room, this.at, rope[next]!)) next--;
    trail.splice(0, Math.min(next, trail.length - 1));
    return rope.slice(next);
  }

  private advance(rope: Spot[], step: number) {
    while (step > 0) {
      const [to] = rope;
      const left = apart(this.at, to!);
      if (left > step) {
        this.at = { x: between(this.at.x, to!.x, step / left), y: between(this.at.y, to!.y, step / left) };
        return;
      }
      this.at = { ...to! };
      if (rope.length === 1) return;
      rope.shift();
      step -= left;
    }
  }

  private land(now: number) {
    const { room, player } = this;
    const { x, y, direction, heading, moved_at: time } = player;
    const path = beside(room, player, direction, SIDE);
    this.at = beside(room, behind(room, player, GAP), direction, SIDE);
    this.trail = [path];
    this.last = { x, y, heading, time, path };
    this.walkedAt = now;
    this.pet.assign({ ...this.at, vx: 0, vy: 0, direction, moved_at: now, carried: false });
  }

  private route(): Spot[] {
    const { room, player, last } = this;
    const spot = { x: player.x, y: player.y };
    const path = beside(room, player, player.heading, SIDE);
    if (isOpen(room, last.path, path)) return [path];
    return isOpen(room, last.path, spot) ? [spot] : [{ x: last.x, y: last.y }, spot];
  }

  private pace() {
    const { player } = this;
    if (!player.moving) return 0;
    return footSpeed(player.run ? realtimeConfig.run_speed_px_per_s : realtimeConfig.move_speed_px_per_s, player, player.moved_at, drinkBoosts);
  }

  private tell({ x, y }: Spot, vx: number, vy: number, direction: string, now: number) {
    const { pet } = this;
    const isMoving = Math.hypot(vx, vy) > 0;
    const isSame = isMoving === Math.hypot(pet.vx, pet.vy) > 0 && Math.hypot(vx - pet.vx, vy - pet.vy) < VEER && direction === pet.direction;
    if (isSame && (!isMoving || now - pet.moved_at < realtimeConfig.report_repeat_ms)) return;
    pet.assign({ x, y, vx, vy, direction, moved_at: now });
  }
}
