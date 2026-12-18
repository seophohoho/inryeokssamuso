import * as Phaser from "phaser";
import { PX } from "../size";

const SLICES: Record<string, [number, number, number]> = {
  window: [24, 5, 5],
  panel: [5, 5, 5],
  tab: [5, 5, 0],
  tab_on: [5, 5, 4],
  card: [2, 2, 2],
  slot: [3, 3, 3],
  callout: [2, 5, 2],
  stage: [2, 2, 14],
  tip: [4, 4, 4],
  plate: [15, 2, 2],
  bubble: [5, 5, 5],
  wood: [3, 3, 3],
  main: [3, 3, 3],
  red: [3, 3, 3],
  off: [3, 3, 3],
  field: [2, 2, 2],
  thumb: [2, 2, 2],
  tag: [1, 1, 1],
  key: [2, 2, 3],
};

const PREFIX = "skin:";

function spans(size: number, source: number, start: number, end: number) {
  const parts: [number, number, number][] = [];
  if (start) parts.push([0, 0, Math.min(start, size)]);
  const middle = source - start - end;
  for (let at = start; at < size - end; at += middle) parts.push([at, start, Math.min(middle, size - end - at)]);
  if (end) parts.push([Math.max(0, size - end), source - end, Math.min(end, size)]);
  return parts;
}

function skinTexture(scene: Phaser.Scene, look: string, w: number, h: number) {
  const key = `${PREFIX}${scene.scene.key}:${look}:${w}x${h}`;
  if (scene.textures.exists(key)) return key;
  const [top, side, bottom] = SLICES[look] ?? SLICES[look.split("_")[0]];
  const frame = scene.textures.getFrame("ui", look);
  const canvas = scene.textures.createCanvas(key, w, h)!;
  const image = frame.source.image as HTMLImageElement;
  for (const [dy, sy, sh] of spans(h, frame.cutHeight, top, bottom)) {
    for (const [dx, sx, sw] of spans(w, frame.cutWidth, side, side)) {
      canvas.context.drawImage(image, frame.cutX + sx, frame.cutY + sy, sw, sh, dx, dy, sw, sh);
    }
  }
  canvas.refresh().setFilter(Phaser.Textures.FilterMode.NEAREST);
  return key;
}

export class Skin extends Phaser.GameObjects.Image {
  constructor(
    scene: Phaser.Scene,
    public look: string,
    private wide: number,
    private tall: number,
  ) {
    super(scene, 0, 0, skinTexture(scene, look, Math.round(wide / PX), Math.round(tall / PX)));
    this.setOrigin(0).setScale(PX);
  }

  dress(look: string, wide = this.wide, tall = this.tall) {
    if (look === this.look && wide === this.wide && tall === this.tall) return this;
    Object.assign(this, { look, wide, tall });
    return this.setTexture(skinTexture(this.scene, look, Math.round(wide / PX), Math.round(tall / PX)));
  }
}

export function dropSkins(scene: Phaser.Scene) {
  const own = `${PREFIX}${scene.scene.key}:`;
  for (const key of scene.textures.getTextureKeys()) if (key.startsWith(own)) scene.textures.remove(key);
}
