export type Box = [number, number, number, number];

export interface Spot {
  x: number;
  y: number;
}

export interface Walker extends Spot {
  half: number;
}

export interface Sizes {
  foot: number;
  ride: number;
  slim: readonly string[];
  mid: number;
  mids: readonly string[];
}

export interface LaptopFrames {
  opening: string[];
  typing: string[];
}

export interface Seat extends Spot {
  id: string;
  facing: string;
  laptop?: Spot & { kinds: Record<string, LaptopFrames> };
}

export const isRest = ({ laptop }: Pick<Seat, "laptop">) => !laptop;

export interface Piece {
  name: string;
  w: number;
  h: number;
  centered: boolean;
  outline: string | null;
  near: number | null;
  crown: number;
  bodies: Box[];
  span?: Box;
  veil?: boolean;
  frames?: [string, number][];
  seats?: Omit<Seat, "id">[];
  lit?: Patch;
  views?: Record<string, Patch>;
  rim?: string;
  leaves?: Patch[];
  shadow?: boolean;
  light?: Light;
}

export type Patch = [string, number, number];

export interface Light {
  reach: number;
  base: number;
  height: number;
  spread: number;
  halo: number;
}

interface ThingData extends Spot {
  piece: string;
  flip?: boolean;
  seat_ids?: string[];
  facility?: string;
  to?: string;
  trip?: Trip;
}

interface RoomData {
  name: string;
  cols: number;
  rows: number;
  cell: number;
  outdoor?: boolean;
  ground: number[];
  layers: { name: string; sorted: boolean; things: ThingData[] }[];
}

export interface RoomsFile {
  half: number;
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
  span: Box | null;
  seats: Seat[];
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
  outdoor: boolean;
  layers: Layer[];
  solids: Box[];
  solidsNear: (x: number, y: number, reach: number) => readonly Box[];
  grounded: (x: number, y: number) => boolean;
}

export const MAX_STEP_MS = 50;
const MAX_STEP_PX = 1;
export const COMPASS: Record<string, [number, number]> = { S: [0, 1], SW: [-1, 1], W: [-1, 0], NW: [-1, -1], N: [0, -1], NE: [1, -1], E: [1, 0], SE: [1, 1] };

export const compass = (x: number, y: number) => Object.keys(COMPASS).find((key) => COMPASS[key][0] === x && COMPASS[key][1] === y)!;

export function facingOf(dx: number, dy: number) {
  const x = dx - dy;
  const y = dx + dy;
  const near = (key: string) => (COMPASS[key][0] * x + COMPASS[key][1] * y) / Math.hypot(...COMPASS[key]);
  return Object.keys(COMPASS).reduce((best, key) => (near(key) > near(best) ? key : best));
}

const INSIDE = 0.5;
const BEHIND = 1;
const SLACK = 1e-9;
const MIRROR: Record<string, string> = { SE: "SW", SW: "SE", NE: "NW", NW: "NE" };

function seatAt({ facing, laptop, ...spot }: Omit<Seat, "id">, id: string, x: number, y: number, flip: boolean): Seat {
  const move = (p: Spot): Spot => (flip ? { x: x + p.y, y: y + p.x } : { x: x + p.x, y: y + p.y });
  return { id, ...move(spot), facing: flip ? MIRROR[facing] : facing, ...(laptop && { laptop: { ...laptop, ...move(laptop) } }) };
}

export interface Mount {
  vehicle?: string | null;
  riding?: boolean;
}

export const ridden = ({ vehicle, riding = true }: Mount) => (vehicle && riding ? vehicle : null);

export const rideSpeed = (vehicle: string | null | undefined, speeds: Readonly<Record<string, number>>, onFoot: number) => (vehicle && speeds[vehicle]) || onFoot;

export interface Sip {
  readonly drink_key: string;
  readonly drink_until: number;
}

export const footSpeed = (onFoot: number, sip: Sip | undefined, at: number, boosts: Readonly<Record<string, number>>) => (sip && at < sip.drink_until ? onFoot * (boosts[sip.drink_key] ?? 1) : onFoot);

export const bodyHalf = (vehicle: string | null | undefined, { foot, ride, slim, mid, mids }: Sizes) => (!vehicle || slim.includes(vehicle) ? foot : mids.includes(vehicle) ? mid : ride);

export const project = (x: number, y: number): Spot => ({ x: x - y, y: (x + y) / 2 });
export const unproject = (x: number, y: number): Spot => ({ x: y + x / 2, y: y - x / 2 });

const BLOCK = 64;
const MARGIN = 64;

function solidsNearIn(solids: Box[], width: number, height: number): Room["solidsNear"] {
  const cols = Math.ceil(width / BLOCK);
  const rows = Math.ceil(height / BLOCK);
  const blocks: Box[][] = Array.from({ length: cols * rows }, () => []);
  const span = (from: number, to: number, count: number) => [Math.max(0, Math.floor((from - MARGIN) / BLOCK)), Math.min(count - 1, Math.floor((to + MARGIN) / BLOCK))];
  for (const box of solids) {
    const [left, right] = span(box[0], box[2], cols);
    const [top, bottom] = span(box[1], box[3], rows);
    for (let r = top; r <= bottom; r++) for (let c = left; c <= right; c++) blocks[r * cols + c].push(box);
  }
  return (x, y, reach) => {
    const c = Math.floor(x / BLOCK);
    const r = Math.floor(y / BLOCK);
    return reach <= MARGIN && c >= 0 && r >= 0 && c < cols && r < rows ? blocks[r * cols + c] : solids;
  };
}

export function buildRoom(file: RoomsFile, name: string): Room {
  const { name: title, cols, rows, cell, outdoor = false, ground, layers: raw } = file.rooms[name];
  const layers = raw.map((layer) => ({
    name: layer.name,
    sorted: layer.sorted,
    things: layer.things.map(({ piece: key, x, y, flip = false, facility = null, to = null, trip = null, seat_ids = [] }): Placed => {
      const piece = file.pieces[key];
      const at = ([a, b, c, d]: Box): Box => (flip ? [x + b, y + a, x + d, y + c] : [x + a, y + b, x + c, y + d]);
      const boxes = piece.bodies.map(at);
      const span = piece.span ? at(piece.span) : (boxes[0] ?? null);
      const seats = seat_ids.flatMap((id, k) => (piece.seats?.[k] ? [seatAt(piece.seats[k], id, x, y, flip)] : []));
      return { key, piece, flip, x, y, facility, to, trip, boxes, span, seats };
    }),
  }));
  const solids = layers.flatMap((layer) => layer.things.flatMap((thing) => thing.boxes));
  return {
    name: title,
    cols,
    rows,
    outdoor,
    layers,
    solids,
    solidsNear: solidsNearIn(solids, cols * cell, rows * cell),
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

const overlap = ({ x, y, half }: Walker, [x0, y0, x1, y1]: Box) => half + Math.min(x - x0, x1 - x, y - y0, y1 - y);

const depth = (p: Walker, boxes: readonly Box[]) => boxes.reduce((most, box) => Math.max(most, overlap(p, box)), INSIDE);

export function sinks(from: Walker, to: Walker, boxes: readonly Box[]) {
  const start = depth(from, boxes);
  return start < from.half && depth(to, boxes) > start + SLACK;
}

export function advance(room: Room, from: Walker, dx: number, dy: number): Walker {
  const to = { ...from, x: from.x + dx, y: from.y + dy };
  const near = room.solidsNear(from.x, from.y, from.half + Math.max(Math.abs(dx), Math.abs(dy)));
  const isLapped = depth(from, near) > INSIDE;
  const first = near
    .filter((box) => !isLapped && touches(to, box))
    .map((box) => contact(from, dx, dy, box))
    .filter(({ x, y }) => (from.x - x) * Math.sign(dx) <= BEHIND && (from.y - y) * Math.sign(dy) <= BEHIND)
    .sort((a, b) => a.time - b.time)[0];
  const at = first ? { ...from, x: first.x, y: first.y } : to;
  return room.grounded(at.x, at.y) && !sinks(from, at, near) ? at : from;
}

export function stride(room: Room, from: Walker, x: number, y: number, speed: number, ms: number): Walker {
  const far = (speed * Math.min(ms, MAX_STEP_MS)) / 1000;
  const steps = Math.max(1, Math.ceil(far / MAX_STEP_PX));
  const reach = far / steps / Math.hypot(x + y, y - x);
  let at = from;
  for (let i = 0; i < steps; i++) at = advance(room, at, (x + y) * reach, (y - x) * reach);
  return at;
}
