import { COMPASS } from "@shared/logic/room";

const TURNS = Object.keys(COMPASS);

export const REVERSE = 96;
export const STEER = { first: 220, next: 110 };

export const veer = (facing: string, way: number) => TURNS[(TURNS.indexOf(facing) + way + TURNS.length) % TURNS.length];
export const behind = (facing: string) => veer(facing, TURNS.length / 2);
export const isBacking = (facing: string, heading: string) => heading === behind(facing);
