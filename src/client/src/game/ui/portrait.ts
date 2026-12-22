import * as Phaser from "phaser";
import { text } from "./flow";
import { BARK, CREAM } from "./theme";

const PREFIX = "photo:";
const LETTER = 0.45;

async function photoTexture(scene: Phaser.Scene, url: string, size: number) {
  const key = `${PREFIX}${size}:${url}`;
  if (scene.textures.exists(key)) return key;
  const image = new Image();
  image.src = url;
  await image.decode();
  if (!scene.sys.isActive()) return null;
  if (scene.textures.exists(key)) return key;
  const canvas = scene.textures.createCanvas(key, size, size)!;
  const { context } = canvas;
  context.imageSmoothingEnabled = true;
  context.imageSmoothingQuality = "high";
  context.beginPath();
  context.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2);
  context.clip();
  context.drawImage(image, 0, 0, size, size);
  canvas.refresh().setFilter(Phaser.Textures.FilterMode.LINEAR);
  return key;
}

export class Portrait extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, nickname: string, url: string | null | undefined, size: number) {
    super(scene);
    const plate = new Phaser.GameObjects.Arc(scene, size / 2, size / 2, size / 2, 0, 360, false, Phaser.Display.Color.HexStringToColor(BARK).color);
    const letter = text(scene, [...nickname][0]?.toUpperCase() ?? "", { size: Math.round(size * LETTER), bold: true, color: CREAM });
    letter.setPosition(Math.round((size - letter.width) / 2), Math.round((size - letter.height) / 2));
    this.add([plate, letter]).setSize(size, size);
    if (url) void this.dress(url, size);
  }

  private async dress(url: string, size: number) {
    const key = await photoTexture(this.scene, url, size).catch(() => null);
    if (!key || !this.scene) return;
    this.removeAll(true);
    this.add(new Phaser.GameObjects.Image(this.scene, 0, 0, key).setOrigin(0));
  }
}

export function dropPhotos(scene: Phaser.Scene) {
  for (const key of scene.textures.getTextureKeys()) if (key.startsWith(PREFIX)) scene.textures.remove(key);
}
