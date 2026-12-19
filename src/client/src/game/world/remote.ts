import realtime from "@shared/config/realtime.json";
import { COMPASS, MAX_STEP_MS, stride, type Room } from "@shared/logic/room";
import type { Character, Player } from "@shared/types/contracts";
import type { ClosetFile } from "../character/closet";
import type { Figure } from "../character/figure";
import { lookOf, sameLook, type Look } from "../character/look";
import type { Overhead } from "../hud/overhead";

const DELAY = realtime.patch_rate_ms * 2;
const AHEAD = realtime.report_repeat_ms * 2;
const FIELDS = ["time", "x", "y", "direction", "heading", "moving", "run"] as const;

interface Mark {
  time: number;
  x: number;
  y: number;
  direction: string;
  heading: string;
  moving: boolean;
  run: boolean;
}

function lookFrom(closet: ClosetFile, { avatar_key, skin_color, outfit }: Player) {
  const { hair = null, hair_color = null, hat = null, glasses = null, top, bottom, shoes = null, laptop } = outfit;
  return lookOf(closet, { avatar_key, skin_color, outfit: { hair, hair_color, hat, glasses, top, bottom, shoes, laptop } } as Character);
}

export class Remote {
  look: Look | null = null;
  at = { x: 0, y: 0 };
  private shown: Mark | null = null;
  private latest: Mark | null = null;
  private ahead: Mark[] = [];

  constructor(
    readonly figure: Figure,
    readonly overhead: Overhead,
    private readonly room: Room,
    private readonly half: number,
  ) {}

  sample({ x, y, direction, heading, moving, run, moved_at }: Player) {
    const mark: Mark = { time: moved_at, x, y, direction, heading, moving, run };
    const { latest, shown } = this;
    if (latest && FIELDS.every((field) => latest[field] === mark[field])) return;
    this.latest = mark;
    if (!shown || (!this.ahead.length && mark.time <= shown.time)) this.shown = { ...mark };
    else this.ahead.push(mark);
  }

  dress(closet: ClosetFile, player: Player) {
    const look = lookFrom(closet, player);
    if (this.look && sameLook(look, this.look)) return null;
    this.look = look;
    return this.figure.wear(look);
  }

  view(serverNow: number) {
    const now = serverNow - DELAY;
    const shown = this.shown!;
    while (this.ahead.length && this.ahead[0].time <= now) Object.assign(shown, this.ahead.shift());
    const span = now - shown.time;
    const [next] = this.ahead;
    if (span > 0 && shown.moving && next) {
      const part = span / (next.time - shown.time);
      shown.x += (next.x - shown.x) * part;
      shown.y += (next.y - shown.y) * part;
    } else if (span > 0 && shown.moving) {
      this.reckon(shown, Math.min(now, this.latest!.time + AHEAD) - shown.time);
    }
    shown.time = Math.max(shown.time, now);
    this.at = { x: shown.x, y: shown.y };
    return shown;
  }

  private reckon(mark: Mark, ms: number) {
    const [x, y] = COMPASS[mark.heading];
    const speed = mark.run ? realtime.run_speed_px_per_s : realtime.move_speed_px_per_s;
    let at = { x: mark.x, y: mark.y, half: this.half };
    for (let left = ms; left > 0; left -= MAX_STEP_MS) at = stride(this.room, at, x, y, speed, left);
    mark.x = at.x;
    mark.y = at.y;
  }

  destroy() {
    this.figure.destroy();
    this.overhead.destroy();
  }
}
