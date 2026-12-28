import type * as Phaser from "phaser";
import { project, type Box, type Spot } from "@shared/logic/room";
import type { WalkingPet } from "@shared/types/contracts";
import type { ClosetFile } from "../character/closet";
import type { Crown } from "../character/figure";
import { bringPet, petItem } from "../character/sheets";
import type { NameTag } from "../hud/nametag";
import { realtime } from "../realtime";
import { TURN_MS, veer } from "./drive";

const DELAY = realtime.patch_rate_ms * 2;
const AHEAD = realtime.report_repeat_ms * 2;
const HALF = 4;
const TALL = 24;
const REST_MS = 1500;
const LEAP = 160;
const LAPSE = 60_000;
const RETRY_MS = 3000;
const SLIP = 0.75;
const HOVER = { ms: 2400, sway: 2, pace: 0.4, perch: 4 };
const SHADOW = { key: "pet_shadow", width: 14, height: 7, color: 0x21151a, alpha: 0.4 };
const UNDER = Math.floor(SHADOW.height / 2) / SHADOW.height;

type Mark = Pick<WalkingPet, "x" | "y" | "vx" | "vy" | "direction"> & { time: number };

function shadowTexture(scene: Phaser.Scene) {
  const { key, width, height, color } = SHADOW;
  if (scene.textures.exists(key)) return key;
  const pen = scene.make.graphics({}, false).fillStyle(color);
  for (let y = 0; y < height; y++) {
    const up = (2 * y + 1) / height - 1;
    const half = Math.round((width / 2) * Math.sqrt(1 - up * up));
    pen.fillRect(width / 2 - half, y, half * 2, 1);
  }
  pen.generateTexture(key, width, height).destroy();
  return key;
}

export class PetFigure {
  isCarried = false;
  private readonly shadow: Phaser.GameObjects.Image;
  private image: Phaser.GameObjects.Image | null = null;
  private kind = "";
  private shown: Mark | null = null;
  private ahead: Mark[] = [];
  private heard = 0;
  private clock = 0;
  private pose = "";
  private facing = "";
  private turnIn = 0;
  private still = REST_MS;
  private aloft = 0;
  private drift = 0;
  private readonly phase = Math.random() * LAPSE;
  private isGone = false;
  private readonly gap: Spot = { x: 0, y: 0 };

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly closet: ClosetFile,
    floor: number,
    readonly tag: NameTag,
  ) {
    this.shadow = scene.add.image(0, 0, shadowTexture(scene)).setOrigin(0.5, UNDER).setAlpha(SHADOW.alpha).setDepth(floor).setVisible(false);
  }

  get box(): Box {
    const { x, y } = this.shown!;
    return [x - HALF, y - HALF, x + HALF, y + HALF];
  }

  get pictures() {
    return this.image ? [this.image] : [];
  }

  get spot(): Spot {
    return { x: this.shadow.x, y: this.shadow.y };
  }

  get top(): Spot {
    return { x: this.shadow.x, y: this.shadow.y - TALL - this.aloft };
  }

  sample({ pet_key, nickname, x, y, vx, vy, direction, moved_at, carried }: WalkingPet) {
    this.tag.rename(nickname);
    if (pet_key !== this.kind) void this.dress(pet_key);
    const mark: Mark = { time: moved_at, x, y, vx, vy, direction };
    const last = this.ahead.at(-1) ?? this.shown;
    if (last && moved_at === this.heard) return;
    this.heard = moved_at;
    const isCut = carried || this.isCarried;
    this.isCarried = carried;
    if (!this.shown || isCut || Math.hypot(x - last!.x, y - last!.y) > LEAP) {
      this.shown = { ...mark };
      this.ahead = [];
      this.facing = direction;
    } else {
      this.ahead.push(mark);
    }
  }

  walk(serverNow: number, ms: number, owner?: Spot) {
    const mark = this.view(serverNow - DELAY);
    const isMoving = Math.hypot(mark.vx, mark.vy) > 0;
    this.still = isMoving ? 0 : this.still + ms;
    const pose = isMoving || this.aloft ? "walk" : this.still < REST_MS ? "idle" : "sit";
    const speed = isMoving ? Math.max(1, Math.hypot(mark.vx, mark.vy) / realtime.move_speed_px_per_s) : this.aloft ? HOVER.pace : 1;
    this.play(pose, ms * speed);
    const at = project(mark.x, mark.y);
    const x = isMoving && owner ? this.keep("x", at, owner) : Math.round(at.x);
    const y = isMoving && owner ? this.keep("y", at, owner) : Math.round(at.y);
    this.shadow.setPosition(x, y).setVisible(this.image !== null);
    this.turn((this.ahead[0] ?? mark).direction, ms);
    this.image?.setPosition(x, y - this.hover(ms, this.aloft)).setFrame(this.frame);
  }

  ride({ x, y, facing }: Crown, ms: number) {
    this.still = REST_MS;
    this.facing = facing;
    this.play("sit", ms);
    this.shadow.setPosition(x, y).setVisible(false);
    this.image?.setPosition(x, y - this.hover(ms, HOVER.perch)).setFrame(this.frame);
  }

  lift(depth: number) {
    this.image?.setDepth(depth);
  }

  destroy() {
    this.isGone = true;
    this.shadow.destroy();
    this.image?.destroy();
    this.tag.destroy();
  }

  private get frame() {
    const { frames, fps } = this.closet.shape.pet.animations[`${this.pose}_${this.facing}`];
    return frames[Math.floor((this.clock * fps) / 1000) % frames.length];
  }

  private play(pose: string, ms: number) {
    if (pose === this.pose) this.clock += ms;
    else this.clock = pose === "sit" ? this.phase : 0;
    this.pose = pose;
  }

  private hover(ms: number, height: number) {
    if (!this.aloft) return 0;
    this.drift = (this.drift + ms) % HOVER.ms;
    return height + Math.round(Math.sin((this.drift / HOVER.ms) * Math.PI * 2) * HOVER.sway);
  }

  private turn(way: string, ms: number) {
    this.turnIn = Math.max(0, this.turnIn - ms);
    if (way === this.facing || this.turnIn) return;
    this.facing = veer(this.facing, way);
    this.turnIn = TURN_MS;
  }

  private keep(axis: keyof Spot, at: Spot, owner: Spot) {
    const gap = at[axis] - owner[axis];
    if (Math.abs(gap - this.gap[axis]) > SLIP) this.gap[axis] = Math.round(gap);
    return Math.round(owner[axis]) + this.gap[axis];
  }

  private view(now: number) {
    const shown = this.shown!;
    while (this.ahead.length && this.ahead[0].time <= now) Object.assign(shown, this.ahead.shift());
    const span = now - shown.time;
    if (span <= 0) return shown;
    const [next] = this.ahead;
    if (next) {
      const part = span / (next.time - shown.time);
      shown.x += (next.x - shown.x) * part;
      shown.y += (next.y - shown.y) * part;
    } else {
      const left = Math.max(0, Math.min(now, this.heard + AHEAD) - shown.time) / 1000;
      shown.x += shown.vx * left;
      shown.y += shown.vy * left;
    }
    shown.time = now;
    return shown;
  }

  private async dress(kind: string) {
    this.kind = kind;
    const item = petItem(this.closet, kind);
    if (item) await bringPet(this.scene, this.closet, item.file);
    if (this.isGone || kind !== this.kind || !this.scene.scene.isActive()) return;
    if (!item || !this.scene.textures.exists(item.file)) {
      this.image?.destroy();
      this.image = null;
      if (item) this.scene.time.delayedCall(RETRY_MS, () => !this.isGone && kind === this.kind && void this.dress(kind));
      return;
    }
    const { anchor, frame_width: w, frame_height: h } = this.closet.shape.pet;
    this.image ??= this.scene.add.image(this.shadow.x, this.shadow.y, item.file, 0).setOrigin(anchor.x / w, anchor.y / h);
    this.image.setTexture(item.file, 0);
    this.aloft = item.lift;
  }
}
