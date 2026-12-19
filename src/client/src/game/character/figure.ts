import type * as Phaser from "phaser";
import type { Spot } from "@shared/logic/room";
import type { ClosetFile } from "./closet";
import type { Look } from "./look";
import { bringSheets, sheetKeys } from "./sheets";

const SHADOW = { key: "figure_shadow", width: 22, height: 11, color: 0x21151a, alpha: 0.4 };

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

export class Figure {
  private readonly shadow: Phaser.GameObjects.Image;
  private readonly images: Phaser.GameObjects.Image[] = [];
  private turn = 0;
  private action = "";
  private clock = 0;
  private frame = 0;
  private worn: Look | null = null;
  private wanted: Look | null = null;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly closet: ClosetFile,
    floor: number,
  ) {
    const middle = Math.floor(SHADOW.height / 2) / SHADOW.height;
    this.shadow = scene.add.image(0, 0, shadowTexture(scene)).setOrigin(0.5, middle).setAlpha(SHADOW.alpha).setDepth(floor);
  }

  get spot(): Spot {
    return { x: this.shadow.x, y: this.shadow.y };
  }

  get looks() {
    return [this.worn, this.wanted].filter((look) => look !== null);
  }

  async wear(look: Look) {
    const turn = ++this.turn;
    this.wanted = look;
    await bringSheets(this.scene, this.closet, look);
    if (turn === this.turn && this.scene.scene.isActive()) this.dress(look);
  }

  dress(look: Look) {
    this.worn = look;
    if (this.wanted === look) this.wanted = null;
    const { anchor, frame_width: w, frame_height: h } = this.closet.shape;
    const keys = sheetKeys(this.scene, this.closet, look);
    while (this.images.length > keys.length) this.images.pop()!.destroy();
    keys.forEach((key, i) => {
      if (this.images[i]) this.images[i].setTexture(key, this.frame);
      else this.images.push(this.scene.add.image(0, 0, key, this.frame).setOrigin(anchor.x / w, anchor.y / h));
    });
  }

  destroy() {
    this.turn++;
    this.shadow.destroy();
    for (const image of this.images.splice(0)) image.destroy();
  }

  lift(depth: number) {
    this.images.forEach((image, i) => image.setDepth(depth + i * 1e-2));
  }

  stand(spot: Spot, action: string, ms: number) {
    const x = Math.round(spot.x);
    const y = Math.round(spot.y);
    this.clock = action === this.action ? this.clock + ms : 0;
    this.action = action;
    const { frames, fps } = this.closet.shape.animations[action];
    this.frame = frames[Math.floor((this.clock * fps) / 1000) % frames.length];
    this.shadow.setPosition(x, y).setVisible(!action.startsWith("sit_"));
    for (const image of this.images) image.setPosition(x, y).setFrame(this.frame);
  }
}
