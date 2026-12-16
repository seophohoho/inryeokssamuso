import { touches } from './room.js';

const clamp = (v, low, high) => Math.max(low, Math.min(high, v));

function toward(p, thing) {
  const [x0, y0, x1, y1] = thing.box;
  const x = clamp(p.x, x0, x1) - p.x;
  const y = clamp(p.y, y0, y1) - p.y;
  return { x, y, far: Math.hypot(x, y) };
}

export const isNear = (p, thing) => Boolean(thing.box) && touches(p, thing.box, thing.near);

export const canUse = (p, thing, rule) => rule === 'use' || isNear(p, thing);

export function lightUp(things, player, hovered, rule) {
  const lit = new Map();
  for (const thing of things) {
    if (!thing.host && isNear(player, thing)) lit.set(thing, 'white');
    else if (thing === hovered && canUse(player, thing, rule)) lit.set(thing, 'white');
    else if (thing === hovered && rule === 'color') lit.set(thing, 'yellow');
  }
  return lit;
}

export function pickTarget(lit, player, facing, hovered, rule) {
  const usable = [...lit].filter(([, color]) => color === 'white').map(([thing]) => thing);
  if (rule === 'mouse') return usable.includes(hovered) ? hovered : null;
  const rank = thing => {
    if (!thing.box) return [Infinity, 0];
    const t = toward(player, thing);
    const ahead = t.far ? (t.x * facing.x + t.y * facing.y) / t.far : 1;
    return rule === 'facing' ? [-ahead, t.far] : [t.far, -ahead];
  };
  return usable
    .map(thing => ({ thing, key: [...rank(thing), thing === hovered ? 0 : 1] }))
    .sort((a, b) => a.key[0] - b.key[0] || a.key[1] - b.key[1] || a.key[2] - b.key[2])[0]?.thing ?? null;
}
