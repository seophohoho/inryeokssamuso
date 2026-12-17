import { touches, type Box, type Spot, type Walker } from "./room";
import type { Options } from "./options";

export interface Usable {
  box: Box | null;
  near: number;
  host: unknown;
}

export type Light = "white" | "yellow";

const clamp = (v: number, low: number, high: number) => Math.max(low, Math.min(high, v));

function toward(p: Spot, [x0, y0, x1, y1]: Box) {
  const x = clamp(p.x, x0, x1) - p.x;
  const y = clamp(p.y, y0, y1) - p.y;
  return { x, y, far: Math.hypot(x, y) };
}

export const isNear = (p: Walker, thing: Usable) => thing.box !== null && touches(p, thing.box, thing.near);

export const canUse = (p: Walker, thing: Usable, rule: Options["hover"]) => rule === "use" || isNear(p, thing);

export function lightUp<T extends Usable>(things: T[], player: Walker, hovered: T | null, rule: Options["hover"]) {
  const lit = new Map<T, Light>();
  for (const thing of things) {
    if (!thing.host && isNear(player, thing)) lit.set(thing, "white");
    else if (thing === hovered && canUse(player, thing, rule)) lit.set(thing, "white");
    else if (thing === hovered && rule === "color") lit.set(thing, "yellow");
  }
  return lit;
}

export function pickTarget<T extends Usable>(lit: Map<T, Light>, player: Spot, facing: Spot, hovered: T | null, rule: Options["target"]): T | null {
  const usable = [...lit].filter(([, color]) => color === "white").map(([thing]) => thing);
  if (rule === "mouse") return hovered && usable.includes(hovered) ? hovered : null;
  const rank = (thing: T) => {
    if (!thing.box) return [Infinity, 0];
    const t = toward(player, thing.box);
    const ahead = t.far ? (t.x * facing.x + t.y * facing.y) / t.far : 1;
    return rule === "facing" ? [-ahead, t.far] : [t.far, -ahead];
  };
  return (
    usable
      .map((thing) => ({ thing, key: [...rank(thing), thing === hovered ? 0 : 1] }))
      .sort((a, b) => a.key[0] - b.key[0] || a.key[1] - b.key[1] || a.key[2] - b.key[2])[0]?.thing ?? null
  );
}
