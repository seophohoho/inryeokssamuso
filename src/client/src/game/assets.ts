import type * as Phaser from "phaser";
import type { ClosetFile } from "./character/closet";
import roomsUrl from "@shared/config/rooms.json?url";
import type { RoomsFile } from "@shared/logic/room";
import { appVersion } from "./version";
import type { SeasonsFile } from "./world/foliage";

const FONTS = ["Galmuri9", "Galmuri11", "Galmuri11-Bold"] as const;

export const ATLASES = ["hall", "ui", "shelf", "shelf_hair", "shelf_vehicle", "gacha_show", "scout_show"] as const;

const gameUrl = (path: string) => `${import.meta.env.BASE_URL}game/${path}`;

export const assetUrl = (path: string) => `${gameUrl(path)}?v=${appVersion}`;

export function queueAssets(scene: Phaser.Scene) {
  for (const name of ATLASES) scene.load.atlas(name, assetUrl(name + ".png"), assetUrl(name + ".json"));
  for (const name of FONTS) scene.load.font(name, gameUrl(`fonts/${name}.woff2`), "woff2");
  scene.load.json("rooms", roomsUrl);
  scene.load.json("closet", assetUrl("closet.json"));
  scene.load.json("seasons", assetUrl("seasons.json"));
}

export const roomsFile = (scene: Phaser.Scene) => scene.cache.json.get("rooms") as RoomsFile;
export const seasonsFile = (scene: Phaser.Scene) => scene.cache.json.get("seasons") as SeasonsFile;
export const closetFile = (scene: Phaser.Scene) => scene.cache.json.get("closet") as ClosetFile;
