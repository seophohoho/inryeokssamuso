import { SLOTS } from './wardrobe/outfit.js';

const CELL = 32;
const FLIP = 0x80000000;
const INSIDE = 0.5;

const ROOT = new URL('../', import.meta.url);

const extras = item => Object.fromEntries((item.properties ?? []).map(p => [p.name, p.value]));

export const asset = path => new URL(path, ROOT).href;
export const project = (x, y) => ({ x: x - y, y: (x + y) / 2 });
export const unproject = (x, y) => ({ x: y + x / 2, y: y - x / 2 });

async function json(path) {
  const answer = await fetch(asset(path));
  if (!answer.ok) throw new Error(`${path} 파일을 읽지 못했습니다 (${answer.status})`);
  return answer.json();
}

function bodiesOf(tile, w, h) {
  return (tile.objectgroup?.objects ?? []).filter(o => o.polygon).map(o => {
    const spots = o.polygon.map(p => {
      const side = (o.x + p.x - w / 2) / 2;
      const down = o.y + p.y - h;
      return [down + side, down - side];
    });
    const a = spots.map(s => s[0]);
    const b = spots.map(s => s[1]);
    return [Math.min(...a), Math.min(...b), Math.max(...a), Math.max(...b)];
  });
}

function piecesOf(set, first) {
  const centered = set.objectalignment === 'center';
  const url = path => new URL(path, new URL('tiled/', ROOT)).href;
  return (set.tiles ?? []).map(tile => {
    const w = tile.imagewidth ?? set.tilewidth;
    const h = tile.imageheight ?? set.tileheight;
    const extra = extras(tile);
    const image = tile.image ?? set.image;
    return [first + tile.id, {
      name: tile.image ? image.split('/').pop().replace('.png', '') : tile.type,
      texture: image.split('/').pop().replace('.png', ''),
      url: url(image),
      sheet: tile.image ? null : { frameWidth: set.tilewidth, frameHeight: set.tileheight },
      frame: tile.image ? undefined : tile.id,
      outline: extra.outline ?? null,
      near: extra.near ?? null,
      bodies: bodiesOf(tile, w, h),
      w, h, centered,
    }];
  });
}

export async function loadRoom(name) {
  const [map, manifest] = await Promise.all([json(`tiled/${name}.tmj`), json('manifest.json')]);
  const sets = await Promise.all(map.tilesets.map(t => (t.source ? json('tiled/' + t.source) : t)));
  const pieces = new Map(sets.flatMap((s, i) => piecesOf(s, map.tilesets[i].firstgid)));
  const ground = map.layers.find(l => l.name === 'floor').data;

  const layers = map.layers.filter(l => l.visible).map(layer => {
    const spots = layer.type === 'tilelayer'
      ? layer.data.map((gid, i) => ({ gid, x: (i % map.width + 1) * CELL, y: (Math.floor(i / map.width) + 1) * CELL }))
      : (layer.objects ?? []).filter(o => o.gid && o.visible);
    return {
      name: layer.name,
      objects: layer.type === 'objectgroup',
      sorted: layer.draworder === 'topdown',
      things: spots.filter(s => s.gid).map(spot => {
        const { gid, x, y } = spot;
        const flip = gid >= FLIP;
        const piece = pieces.get(gid & 0x1fffffff);
        const bodies = piece.bodies.map(([a, b, c, d]) => (flip ? [b, a, d, c] : [a, b, c, d]));
        return { piece, flip, x, y, facility: extras(spot).facility, boxes: bodies.map(([a, b, c, d]) => [x + a, y + b, x + c, y + d]) };
      }),
    };
  });

  return {
    cols: map.width,
    rows: map.height,
    closet: Object.fromEntries(Object.values(SLOTS).map(({ list }) => [list, manifest[list]])),
    pieces: [...pieces.values()],
    layers,
    solids: layers.flatMap(l => l.things.flatMap(t => t.boxes)),
    grounded: (x, y) => {
      const c = Math.floor(x / CELL);
      const r = Math.floor(y / CELL);
      return c >= 0 && r >= 0 && c < map.width && r < map.height && ground[r * map.width + c] > 0;
    },
  };
}

export function touches(p, [x0, y0, x1, y1], gap = 0) {
  const m = p.half + gap;
  return x0 < p.x + m && x1 > p.x - m && y0 < p.y + m && y1 > p.y - m;
}

function contact(from, dx, dy, box) {
  const x = dx > 0 ? box[0] - from.half : box[2] + from.half;
  const y = dy > 0 ? box[1] - from.half : box[3] + from.half;
  const tx = dx ? (x - from.x) / dx : -Infinity;
  const ty = dy ? (y - from.y) / dy : -Infinity;
  const time = Math.max(0, tx, ty);
  return {
    time,
    x: tx >= ty ? x : from.x + dx * time,
    y: tx >= ty ? from.y + dy * time : y,
  };
}

export function advance(room, from, dx, dy) {
  const to = { ...from, x: from.x + dx, y: from.y + dy };
  const first = room.solids
    .filter(box => touches(to, box) && !touches(from, box, -INSIDE))
    .map(box => contact(from, dx, dy, box))
    .sort((a, b) => a.time - b.time)[0];
  const at = first ? { ...from, x: first.x, y: first.y } : to;
  return room.grounded(at.x, at.y) ? at : from;
}
