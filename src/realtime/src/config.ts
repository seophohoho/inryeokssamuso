import { readFileSync } from "node:fs";
import type { RoomsFile } from "../../shared/logic/room.js";
import type { DrinksConfig, RealtimeConfig, SeatsConfig } from "../../shared/types/contracts.js";

const read = <T>(name: string): T => JSON.parse(readFileSync(new URL(`../../shared/config/${name}.json`, import.meta.url), "utf8"));

export const realtimeConfig = read<RealtimeConfig>("realtime");
export const roomsFile = read<RoomsFile>("rooms");
export const seatsConfig = read<SeatsConfig>("seats");
export const drinksConfig = read<DrinksConfig>("drinks");
export const drinkBoosts = Object.fromEntries(drinksConfig.drinks.map(({ drink_key, speed_multiplier }) => [drink_key, speed_multiplier]));

export function secret(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name}가 없습니다.`);
  return value;
}
