import type * as Phaser from "phaser";
import { assetUrl } from "../assets";
import { cutOf, type ClosetFile } from "./closet";
import { dyeOnto, type Tint } from "./dye";
import { layersOf, paintOf, rideOf, vehicleOf, type Look } from "./look";

const PETS = "characters/pet/";
const isSheet = (key: string) => key.startsWith("characters/") && !key.startsWith(PETS);

export function queueSheets(scene: Phaser.Scene, closet: ClosetFile, look: Look) {
  const { frame_width: frameWidth, frame_height: frameHeight, ride } = closet.shape;
  const car = rideOf(closet, look);
  const sheets = layersOf(closet, look).map(({ file }) => ({ file, frameWidth, frameHeight }));
  if (car) {
    const cut = cutOf(closet, car);
    sheets.push({ file: car.file, frameWidth: cut.frame_width, frameHeight: cut.frame_height });
    sheets.push({ file: ride.smoke.file, frameWidth: ride.smoke.frame_width, frameHeight: ride.smoke.frame_height });
  }
  const missing = sheets.filter(({ file }) => !scene.textures.exists(file));
  for (const { file, ...frame } of missing) scene.load.spritesheet(file, assetUrl(file + ".png"), frame);
  return missing.length > 0;
}

export async function bringSheets(scene: Phaser.Scene, closet: ClosetFile, look: Look) {
  if (!queueSheets(scene, closet, look)) return;
  await new Promise<void>((done) => {
    scene.load.once("complete", () => done());
    scene.load.start();
  });
}

export const petItem = (closet: ClosetFile, name: string) => closet.items.pet.find((item) => item.name === name) ?? null;

export const petFile = (closet: ClosetFile, name: string) => petItem(closet, name)?.file ?? null;

export async function bringPet(scene: Phaser.Scene, { shape }: ClosetFile, file: string) {
  if (scene.textures.exists(file)) return;
  const { frame_width: frameWidth, frame_height: frameHeight } = shape.pet;
  scene.load.spritesheet(file, assetUrl(file + ".png"), { frameWidth, frameHeight });
  await new Promise<void>((done) => {
    scene.load.once("complete", () => done());
    scene.load.start();
  });
}

interface Cut {
  frame_width: number;
  frame_height: number;
}

function dyed(scene: Phaser.Scene, { frame_width: frameWidth, frame_height: frameHeight }: Cut, file: string, tint: Tint) {
  const { textures } = scene;
  const key = file + tint.color;
  if (textures.exists(key)) return key;
  const image = textures.get(file).getSourceImage() as HTMLImageElement;
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  dyeOnto(canvas.getContext("2d", { willReadFrequently: true })!, image, tint);
  textures.addSpriteSheet(key, canvas as unknown as HTMLImageElement, { frameWidth, frameHeight });
  return key;
}

export const sheetKeys = (scene: Phaser.Scene, closet: ClosetFile, look: Look) =>
  layersOf(closet, look)
    .filter(({ file }) => scene.textures.exists(file))
    .map(({ file, tint }) => (tint ? dyed(scene, closet.shape, file, tint) : file));

export function rideKey(scene: Phaser.Scene, closet: ClosetFile, look: Look) {
  const car = rideOf(closet, look);
  if (!car || !scene.textures.exists(car.file)) return null;
  const tint = car.steed ? null : paintOf(look);
  return tint ? dyed(scene, cutOf(closet, car), car.file, tint) : car.file;
}

export function dropSheets(scene: Phaser.Scene, closet: ClosetFile, looks: Look[], onlyDyed = false) {
  const kept = new Set(looks.flatMap((look) => layersOf(closet, look)).flatMap(({ file, tint }) => [file, file + (tint?.color ?? "")]));
  for (const look of looks) {
    const file = vehicleOf(closet, look)?.file ?? "";
    kept.add(file).add(file + (look.vehicle_color ?? ""));
  }
  for (const key of scene.textures.getTextureKeys()) if (isSheet(key) && !kept.has(key) && (!onlyDyed || key.includes("#"))) scene.textures.remove(key);
}
