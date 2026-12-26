import type * as Phaser from "phaser";
import { project, type Box, type Spot } from "@shared/logic/room";
import type { WalkingPet } from "@shared/types/contracts";
import type { ClosetFile } from "../character/closet";
import { bringPet, petFile } from "../character/sheets";
import type { NameTag } from "../hud/nametag";
import { realtime } from "../realtime";

const DELAY = realtime.patch_rate_ms * 2;
const AHEAD = realtime.report_repeat_ms * 2;
const HALF = 4;
const TALL = 24;
const REST_MS = 1500;
const LEAP = 160;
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
  private readonly shadow: Phaser.GameObjects.Image;
  private image: Phaser.GameObjects.Image | null = null;
  private kind = "";
  private shown: Mark | null = null;
  private ahead: Mark[] = [];
  private clock = 0;
  private pose = "";
  private still = REST_MS;
  private isGone = false;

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

  get top(): Spot {
    return { x: this.shadow.x, y: this.shadow.y - TALL };
  }

  sample({ pet_key, nickname, x, y, vx, vy, direction, moved_at }: WalkingPet) {
    this.tag.rename(nickname);
    if (pet_key !== this.kind) void this.dress(pet_key);
    const mark: Mark = { time: moved_at, x, y, vx, vy, direction };
    const last = this.ahead.at(-1) ?? this.shown;
    if (last && last.time === moved_at) return;
    if (!this.shown || Math.hypot(x - last!.x, y - last!.y) > LEAP) {
      this.shown = { ...mark };
      this.ahead = [];
    } else {
      this.ahead.push(mark);
    }
  }

  walk(serverNow: number, ms: number) {
    const mark = this.view(serverNow - DELAY);
    const isMoving = Math.hypot(mark.vx, mark.vy) > 0;
    this.still = isMoving ? 0 : this.still + ms;
    const pose = isMoving ? "walk" : this.still < REST_MS ? "idle" : "sit";
    const speed = isMoving ? Math.max(1, Math.hypot(mark.vx, mark.vy) / realtime.move_speed_px_per_s) : 1;
    this.clock = pose === this.pose ? this.clock + ms * speed : 0;
    this.pose = pose;
    const at = project(mark.x, mark.y);
    const x = Math.round(at.x);
    const y = Math.round(at.y);
    this.shadow.setPosition(x, y).setVisible(this.image !== null);
    const { frames, fps } = this.closet.shape.pet.animations[`${pose}_${mark.direction}`];
    this.image?.setPosition(x, y).setFrame(frames[Math.floor((this.clock * fps) / 1000) % frames.length]);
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
      const left = Math.min(span, AHEAD) / 1000;
      shown.x += shown.vx * left;
      shown.y += shown.vy * left;
    }
    shown.time = now;
    return shown;
  }

  private async dress(kind: string) {
    this.kind = kind;
    const file = petFile(this.closet, kind);
    if (file) await bringPet(this.scene, this.closet, file);
    if (this.isGone || kind !== this.kind || !this.scene.scene.isActive()) return;
    if (!file || !this.scene.textures.exists(file)) {
      this.image?.destroy();
      this.image = null;
      return;
    }
    const { anchor, frame_width: w, frame_height: h } = this.closet.shape.pet;
    this.image ??= this.scene.add.image(this.shadow.x, this.shadow.y, file, 0).setOrigin(anchor.x / w, anchor.y / h);
    this.image.setTexture(file, 0);
  }
}
