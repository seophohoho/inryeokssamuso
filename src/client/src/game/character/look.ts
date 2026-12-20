import type { Character, CharacterSave } from "@shared/types/contracts";
import { isStarter } from "./catalog";
import { BARE, BY_BODY, SLOTS, fitting, type ClosetFile, type Slot, type Worn } from "./closet";
import { HAIR, PAINT, readHex, SKIN, type Tint } from "./dye";

const ORDER: Worn[] = ["body", "shoes", "bottom", "top", "glasses", "hair", "hat"];

export type Look = { body: string; skin_color: string; hair_color: string | null; vehicle_color: string | null } & Record<Exclude<Slot, "body">, string | null>;

export interface LayerOf {
  file: string;
  tint: Tint | null;
}

const given = (closet: ClosetFile, slot: Slot, body: string) => fitting(closet, slot, body).find(({ name }) => isStarter(slot, name))?.name ?? null;

export const starter = (closet: ClosetFile, body: string) => Object.fromEntries(BY_BODY.map((slot) => [slot, given(closet, slot, body)])) as Pick<Look, (typeof BY_BODY)[number]>;

export const sameLook = (a: Look, b: Look) =>
  a.skin_color === b.skin_color && a.hair_color === b.hair_color && a.vehicle_color === b.vehicle_color && SLOTS.every((slot) => a[slot] === b[slot]);

export const dyedSkin = ({ skin_color }: Look) => (skin_color === SKIN.natural ? null : skin_color);

export function lookOf(closet: ClosetFile, saved: Character | null): Look {
  return mend(closet, saved && { ...saved.outfit, body: saved.avatar_key, skin_color: saved.skin_color });
}

export function outfitOf({ body, skin_color, hair, hair_color, hat, glasses, top, bottom, shoes, laptop, vehicle, vehicle_color }: Look): CharacterSave {
  return { avatar_key: body, skin_color, outfit: { hair, hair_color, hat, glasses, top: top!, bottom: bottom!, shoes, laptop: laptop!, vehicle, vehicle_color } };
}

export const rideOf = (closet: ClosetFile, look: Look) => closet.items.vehicle.find(({ name }) => name === look.vehicle) ?? null;

const tinted = (shades: Tint["shades"], color: string | null) => (color ? { shades, color } : null);

export const paintOf = (look: Look) => tinted(PAINT, look.vehicle_color);

function mend(closet: ClosetFile, saved: Partial<Record<keyof Look, unknown>> | null): Look {
  const bodies = closet.items.body;
  const body = (bodies.find((item) => item.name === saved?.body) ?? bodies[0]).name;
  const skin_color = readHex(saved?.skin_color) ?? SKIN.natural;
  const look: Look = { body, skin_color, hat: null, glasses: null, vehicle: null, laptop: given(closet, "laptop", body), hair_color: readHex(saved?.hair_color), vehicle_color: readHex(saved?.vehicle_color), ...starter(closet, body) };
  for (const slot of SLOTS) {
    if (slot === "body") continue;
    const name = saved?.[slot];
    if (name === null && BARE[slot]) look[slot] = null;
    const item = fitting(closet, slot, body).find((known) => known.name === name);
    if (item) look[slot] = item.name;
  }
  return look;
}

export function layersOf(closet: ClosetFile, look: Look): LayerOf[] {
  return ORDER.flatMap((slot) => {
    const item = closet.items[slot].find((known) => known.name === look[slot]);
    if (!item) return [];
    if (slot === "body") return [{ file: item.file, tint: tinted(SKIN, dyedSkin(look)) }];
    if (slot !== "hair") return [{ file: item.file, tint: null }];
    return [{ file: look.hat ? (item.hat_file ?? item.file) : item.file, tint: tinted(HAIR, look.hair_color) }];
  });
}
