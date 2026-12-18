export type Box = [number, number, number, number];

export interface Spot {
  x: number;
  y: number;
}

export interface Walker extends Spot {
  half: number;
}

export interface Seat extends Spot {
  id: string;
  facing: string;
  laptop: Spot & { opening: string[]; typing: string[] };
}

export interface Piece {
  name: string;
  w: number;
  h: number;
  centered: boolean;
  outline: string | null;
  near: number | null;
  crown: number;
  bodies: Box[];
  frames?: [string, number][];
  seat?: Omit<Seat, "id">;
}

interface ThingData extends Spot {
  piece: string;
  flip?: boolean;
  seat_id?: string;
  facility?: string;
  to?: string;
  trip?: Trip;
}

interface RoomData {
  name: string;
  cols: number;
  rows: number;
  cell: number;
  ground: number[];
  layers: { name: string; sorted: boolean; things: ThingData[] }[];
}

export interface RoomsFile {
  pieces: Record<string, Piece>;
  rooms: Record<string, RoomData>;
}

export interface Placed extends Spot {
  key: string;
  piece: Piece;
  flip: boolean;
  facility: string | null;
  to: string | null;
  trip: Trip | null;
  boxes: Box[];
  seat: Seat | null;
}

export interface Layer {
  name: string;
  sorted: boolean;
  things: Placed[];
}

export interface Trip extends Spot {
  room: string;
  facing: string;
}

export interface Room {
  name: string;
  cols: number;
  rows: number;
  layers: Layer[];
  solids: Box[];
  grounded: (x: number, y: number) => boolean;
}

const INSIDE = 0.5;
const MIRROR: Record<string, string> = { SE: "SW", SW: "SE", NE: "NW", NW: "NE" };

function seatAt({ facing, laptop, ...spot }: Omit<Seat, "id">, id: string, x: number, y: number, flip: boolean): Seat {
  const move = (p: Spot): Spot => (flip ? { x: x + p.y, y: y + p.x } : { x: x + p.x, y: y + p.y });
  return { id, ...move(spot), facing: flip ? MIRROR[facing] : facing, laptop: { ...laptop, ...move(laptop) } };
}

export const project = (x: number, y: number): Spot => ({ x: x - y, y: (x + y) / 2 });
export const unproject = (x: number, y: number): Spot => ({ x: y + x / 2, y: y - x / 2 });

export function buildRoom(file: RoomsFile, name: string): Room {
  const { name: title, cols, rows, cell, ground, layers: raw } = file.rooms[name];
  const layers = raw.map((layer) => ({
    name: layer.name,
    sorted: layer.sorted,
    things: layer.things.map(({ piece: key, x, y, flip = false, facility = null, to = null, trip = null, seat_id }): Placed => {
      const piece = file.pieces[key];
      const boxes = piece.bodies.map(([a, b, c, d]): Box => (flip ? [x + b, y + a, x + d, y + c] : [x + a, y + b, x + c, y + d]));
      return { key, piece, flip, x, y, facility, to, trip, boxes, seat: piece.seat && seat_id ? seatAt(piece.seat, seat_id, x, y, flip) : null };
    }),
  }));
  return {
    name: title,
    cols,
    rows,
    layers,
    solids: layers.flatMap((layer) => layer.things.flatMap((thing) => thing.boxes)),
    grounded: (x, y) => {
      const c = Math.floor(x / cell);
      const r = Math.floor(y / cell);
      return c >= 0 && r >= 0 && c < cols && r < rows && ground[r * cols + c] > 0;
    },
  };
}

export function touches(p: Walker, [x0, y0, x1, y1]: Box, gap = 0) {
  const m = p.half + gap;
  return x0 < p.x + m && x1 > p.x - m && y0 < p.y + m && y1 > p.y - m;
}

function contact(from: Walker, dx: number, dy: number, box: Box) {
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

export function advance(room: Room, from: Walker, dx: number, dy: number): Walker {
  const to = { ...from, x: from.x + dx, y: from.y + dy };
  const first = room.solids
    .filter((box) => touches(to, box) && !touches(from, box, -INSIDE))
    .map((box) => contact(from, dx, dy, box))
    .sort((a, b) => a.time - b.time)[0];
  const at = first ? { ...from, x: first.x, y: first.y } : to;
  return room.grounded(at.x, at.y) ? at : from;
}
