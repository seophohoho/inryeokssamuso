import { COMPASS } from "@shared/logic/room";

const TURNS = Object.keys(COMPASS);

export const TURN_MS = 50;

export function veer(facing: string, way: string) {
  const from = TURNS.indexOf(facing);
  const gap = (TURNS.indexOf(way) - from + TURNS.length) % TURNS.length;
  if (!gap) return facing;
  return TURNS[(from + (gap <= TURNS.length / 2 ? 1 : -1) + TURNS.length) % TURNS.length];
}
