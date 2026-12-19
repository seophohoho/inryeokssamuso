import realtime from "@shared/config/realtime.json";
import type { Character, Player } from "@shared/types/contracts";
import type { ClosetFile } from "../character/closet";
import type { Figure } from "../character/figure";
import { lookOf, sameLook, type Look } from "../character/look";
import type { Overhead } from "../hud/overhead";

const DELAY = realtime.patch_rate_ms * 2;

interface Sample {
  time: number;
  x: number;
  y: number;
  direction: string;
  moving: boolean;
}

function lookFrom(closet: ClosetFile, { avatar_key, skin_color, outfit }: Player) {
  const { hair = null, hair_color = null, hat = null, glasses = null, top, bottom, shoes = null, laptop } = outfit;
  return lookOf(closet, { avatar_key, skin_color, outfit: { hair, hair_color, hat, glasses, top, bottom, shoes, laptop } } as Character);
}

export class Remote {
  look: Look | null = null;
  at = { x: 0, y: 0 };
  private samples: Sample[] = [];

  constructor(
    readonly figure: Figure,
    readonly overhead: Overhead,
  ) {}

  sample({ x, y, direction, moving }: Player, now: number) {
    const last = this.samples.at(-1);
    if (last && last.x === x && last.y === y && last.direction === direction && last.moving === moving) return;
    if (last && now - last.time > DELAY) this.samples.push({ ...last, time: now - realtime.patch_rate_ms });
    this.samples.push({ time: now, x, y, direction, moving });
  }

  dress(closet: ClosetFile, player: Player) {
    const look = lookFrom(closet, player);
    if (this.look && sameLook(look, this.look)) return null;
    this.look = look;
    return this.figure.wear(look);
  }

  view(now: number) {
    const time = now - DELAY;
    while (this.samples.length > 1 && this.samples[1].time <= time) this.samples.shift();
    const [from, to] = this.samples;
    const part = to && time > from.time ? (time - from.time) / (to.time - from.time) : 0;
    const next = part ? to : from;
    this.at = { x: from.x + ((to?.x ?? from.x) - from.x) * part, y: from.y + ((to?.y ?? from.y) - from.y) * part };
    return { ...next, ...this.at };
  }

  destroy() {
    this.figure.destroy();
    this.overhead.destroy();
  }
}
