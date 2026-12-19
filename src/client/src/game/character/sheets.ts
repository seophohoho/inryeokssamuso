import type * as Phaser from "phaser";
import { assetUrl } from "../assets";
import type { ClosetFile } from "./closet";
import { dyeOnto, type Tint } from "./dye";
import { layersOf, type Look } from "./look";

const isSheet = (key: string) => key.startsWith("characters/");

export function queueSheets(scene: Phaser.Scene, closet: ClosetFile, look: Look) {
  const { frame_width: frameWidth, frame_height: frameHeight } = closet.shape;
  const missing = layersOf(closet, look).filter(({ file }) => !scene.textures.exists(file));
  for (const { file } of missing) scene.load.spritesheet(file, assetUrl(file + ".png"), { frameWidth, frameHeight });
  return missing.length > 0;
}

export async function bringSheets(scene: Phaser.Scene, closet: ClosetFile, look: Look) {
  if (!queueSheets(scene, closet, look)) return;
  await new Promise<void>((done) => {
    scene.load.once("complete", () => done());
    scene.load.start();
  });
}

function dyed(scene: Phaser.Scene, closet: ClosetFile, file: string, tint: Tint) {
  const { textures } = scene;
  const key = file + tint.color;
  if (textures.exists(key)) return key;
  const image = textures.get(file).getSourceImage() as HTMLImageElement;
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  dyeOnto(canvas.getContext("2d", { willReadFrequently: true })!, image, tint);
  const { frame_width: frameWidth, frame_height: frameHeight } = closet.shape;
  textures.addSpriteSheet(key, canvas as unknown as HTMLImageElement, { frameWidth, frameHeight });
  return key;
}

export const sheetKeys = (scene: Phaser.Scene, closet: ClosetFile, look: Look) =>
  layersOf(closet, look)
    .filter(({ file }) => scene.textures.exists(file))
    .map(({ file, tint }) => (tint ? dyed(scene, closet, file, tint) : file));

export function dropSheets(scene: Phaser.Scene, closet: ClosetFile, looks: Look[], onlyDyed = false) {
  const kept = new Set(looks.flatMap((look) => layersOf(closet, look)).flatMap(({ file, tint }) => [file, file + (tint?.color ?? "")]));
  for (const key of scene.textures.getTextureKeys()) if (isSheet(key) && !kept.has(key) && (!onlyDyed || key.includes("#"))) scene.textures.remove(key);
}
