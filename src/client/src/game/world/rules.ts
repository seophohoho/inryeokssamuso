import { touches, type Box, type Spot, type Walker } from "@shared/logic/room";

export interface Usable {
  box: Box | null;
  near: number;
  host: unknown;
}

const clamp = (v: number, low: number, high: number) => Math.max(low, Math.min(high, v));

function toward(p: Spot, [x0, y0, x1, y1]: Box) {
  const x = clamp(p.x, x0, x1) - p.x;
  const y = clamp(p.y, y0, y1) - p.y;
  return { x, y, far: Math.hypot(x, y) };
}

export const isNear = (p: Walker, thing: Usable) => thing.box !== null && touches(p, thing.box, thing.near);

export function lightUp<T extends Usable>(things: T[], player: Walker, hovered: T | null) {
  return new Set(things.filter((thing) => thing === hovered || (!thing.host && isNear(player, thing))));
}

export function pickTarget<T extends Usable>(lit: Set<T>, player: Spot, facing: Spot, hovered: T | null): T | null {
  const rank = (thing: T) => {
    if (!thing.box) return [Infinity, 0];
    const t = toward(player, thing.box);
    return [t.far, t.far ? -(t.x * facing.x + t.y * facing.y) / t.far : -1];
  };
  return (
    [...lit]
      .map((thing) => ({ thing, key: [...rank(thing), thing === hovered ? 0 : 1] }))
      .sort((a, b) => a.key[0] - b.key[0] || a.key[1] - b.key[1] || a.key[2] - b.key[2])[0]?.thing ?? null
  );
}
