import * as Phaser from "phaser";
import { project, unproject, type Box, type Placed, type Room, type Spot } from "@shared/logic/room";
import { DROP, Ripples } from "./ripples";

const CELL = 32;
const FINE = 8;
const LAND = 0;
const LAKE = 1;
const DECK = 2;
const FAR = 1e6;
const PROBE = 8;
const PLAIN = { alpha: 0.4, tint: 0xa9d3e6 };
const BOB = { ms: 2600, px: 1 };
const LONG = 2;
const BRIDGE = /_deck_/;
const LOOP_S = 3600;
const DEEP = 1e6;
const MURK = 0.62;
export const ECHO = { back: -1, front: 1e5, above: 0.6 };

type Picture = Phaser.GameObjects.Image;

export interface Fixed {
  image: Picture;
  span: Box;
  afloat: boolean;
  depth: number | null;
}

export interface Mover {
  images: Picture[];
  foot: Spot;
}

interface Survey {
  wide: number;
  tall: number;
  kinds: Uint8Array;
}

export const hasWater = (room: Room) => room.layers.some(({ name }) => name === "water");

export const isLive = (scene: Phaser.Scene) => scene.renderer.type === Phaser.WEBGL;

function survey({ cols, rows, layers }: Room): Survey {
  const size = CELL / FINE;
  const wide = cols * size;
  const tall = rows * size;
  const kinds = new Uint8Array(wide * tall);
  const paint = (name: string, kindAt: (thing: Placed, x: number, y: number, old: number) => number) => {
    for (const thing of layers.find((layer) => layer.name === name)?.things ?? []) {
      for (let j = 0; j < size; j++) {
        for (let i = 0; i < size; i++) {
          const x = thing.x - CELL + (i + 0.5) * FINE;
          const y = thing.y - CELL + (j + 0.5) * FINE;
          const k = Math.floor(y / FINE) * wide + Math.floor(x / FINE);
          kinds[k] = kindAt(thing, x, y, kinds[k]);
        }
      }
    }
  };
  paint("water", () => LAKE);
  paint("floor", ({ boxes, piece }, x, y, old) => {
    if (old === LAKE && BRIDGE.test(piece.name)) return DECK;
    return boxes.some(([x0, y0, x1, y1]) => x0 <= x && x < x1 && y0 <= y && y < y1) ? LAKE : LAND;
  });
  return { wide, tall, kinds };
}

function distances({ wide, tall, kinds }: Survey, isGoal: (kind: number) => boolean) {
  const far = Float32Array.from(kinds, (kind) => (isGoal(kind) ? 0 : FAR));
  const pass = (from: number, to: number, step: number) => {
    for (let k = from; k !== to; k += step) {
      const x = k % wide;
      const back = x - step >= 0 && x - step < wide;
      const ahead = x + step >= 0 && x + step < wide;
      const row = k - step * wide;
      if (back) far[k] = Math.min(far[k], far[k - step] + 1);
      if (row < 0 || row >= wide * tall) continue;
      far[k] = Math.min(far[k], far[row] + 1);
      if (back) far[k] = Math.min(far[k], far[row - step] + Math.SQRT2);
      if (ahead) far[k] = Math.min(far[k], far[row + step] + Math.SQRT2);
    }
  };
  pass(0, wide * tall, 1);
  pass(wide * tall - 1, -1, -1);
  return far;
}

function signed(map: Survey) {
  const toLand = distances(map, (kind) => kind === LAND);
  const toShore = distances(map, (kind) => kind !== LAND);
  return toShore.map((far, k) => (map.kinds[k] === LAND ? far - 0.5 : 0.5 - toLand[k]));
}

function shoreTexture(scene: Phaser.Scene, key: string, map: Survey): Phaser.Textures.Texture {
  if (scene.textures.exists(key)) return scene.textures.get(key);
  const { wide, tall, kinds } = map;
  const texture = scene.textures.createCanvas(key, wide, tall)!;
  const image = texture.context.createImageData(wide, tall);
  const far = signed(map);
  kinds.forEach((kind, k) => {
    image.data.set([128 + Phaser.Math.Clamp((-far[k] * FINE) / 2, -127, 127), kind === DECK ? 255 : 0, 0, 255], k * 4);
  });
  texture.context.putImageData(image, 0, 0);
  texture.refresh();
  texture.setFilter(Phaser.Textures.FilterMode.LINEAR);
  return texture;
}

class Echo extends Phaser.GameObjects.Image {
  private readonly lean = new Phaser.GameObjects.Components.TransformMatrix();

  shear(slope: number, x: number) {
    this.lean.setTransform(1, slope, 0, 1, 0, -slope * x);
    return this;
  }

  renderWebGL(_: Phaser.Renderer.WebGL.WebGLRenderer, src: Echo, camera: Phaser.Cameras.Scene2D.Camera) {
    camera.addToRenderList(src);
    (this.pipeline as Phaser.Renderer.WebGL.Pipelines.MultiPipeline).batchSprite(src, camera, this.lean);
  }

  renderCanvas(renderer: Phaser.Renderer.Canvas.CanvasRenderer, src: Echo, camera: Phaser.Cameras.Scene2D.Camera) {
    camera.addToRenderList(src);
    renderer.batchSprite(src, src.frame, camera, this.lean);
  }
}

function slopeOf([x0, y0, x1, y1]: Box) {
  const wide = x1 - x0;
  const deep = y1 - y0;
  return wide > deep * LONG ? 1 : deep > wide * LONG ? -1 : 0;
}

export class Water {
  private readonly map: Survey;
  private readonly layer: Phaser.GameObjects.Layer;
  private readonly sorted: { echo: Echo; image: Picture }[] = [];
  private readonly moving: Picture[] = [];
  private readonly pads: { image: Picture; y: number; phase: number }[];
  private readonly effect: Ripples | null = null;
  private readonly bounds: Phaser.Geom.Rectangle;
  private readonly still = window.matchMedia("(prefers-reduced-motion: reduce)");
  private readonly live: boolean;

  constructor(
    private readonly scene: Phaser.Scene,
    room: Room,
    name: string,
    depth: number,
    fixed: Fixed[],
    pads: Picture[],
    sunken: Picture[],
  ) {
    this.map = survey(room);
    this.live = isLive(scene);
    this.layer = scene.add.layer().setDepth(depth);
    this.bounds = this.extent();
    this.pads = pads.map((image) => ({ image, y: image.y, phase: (image.x * 0.021 + image.y * 0.037) % 1 }));
    for (const each of fixed) this.reflect(each);
    for (const image of sunken) this.layer.add(this.dim(image.setAlpha(MURK)).setDepth(DEEP));
    this.moving.push(this.blank());
    if (!this.live) return;
    const { pipelines } = scene.renderer as Phaser.Renderer.WebGL.WebGLRenderer;
    pipelines.addPostPipeline(Ripples.KEY, Ripples);
    this.layer.setPostPipeline(Ripples.KEY);
    this.effect = this.layer.postPipelines[0] as Ripples;
    this.effect.shore = shoreTexture(scene, `shore_${name}`, this.map);
    this.effect.span = { x: room.cols * CELL, y: room.rows * CELL };
  }

  update(camera: Phaser.Cameras.Scene2D.Camera, movers: Mover[], now: number) {
    const x = camera.scrollX + camera.width / 2;
    const y = camera.scrollY + camera.height / 2;
    const seen = new Phaser.Geom.Rectangle(x - camera.width / 2 / camera.zoom, y - camera.height / 2 / camera.zoom, camera.width / camera.zoom, camera.height / camera.zoom);
    const shown = Phaser.Geom.Rectangle.Overlaps(this.bounds, seen);
    this.layer.setVisible(shown);
    if (!shown) return;
    const time = this.still.matches ? 0 : now;
    if (this.effect) Object.assign(this.effect, { x, y, zoom: camera.zoom, time: (time / 1000) % LOOP_S });
    for (const { image, y: rest, phase } of this.pads) image.setY(rest + Math.round(Math.sin((time / BOB.ms + phase) * Math.PI * 2) * BOB.px));
    for (const { echo, image } of this.sorted) if (echo.depth !== image.depth) echo.setDepth(image.depth);
    let used = 0;
    for (const { images, foot } of movers) {
      const shown = images.filter(({ visible }) => visible);
      const half = Math.max(...shown.map(({ width }) => width / 2));
      const tall = Math.max(...shown.map((image) => foot.y - image.y + image.originY * image.height));
      if (!this.isSeen([-half, 0, half, tall], foot, foot.y + DROP, 0)) continue;
      for (const image of shown) {
        const echo = (this.moving[used++] ??= this.blank()).setTexture(image.texture.key, image.frame.name);
        this.lay(echo, image, foot.y + DROP);
        if (echo.depth !== image.depth) echo.setDepth(image.depth);
      }
    }
    this.moving.forEach((echo, i) => echo.setVisible(i < used));
  }

  private blank() {
    const echo = this.dim(new Phaser.GameObjects.Image(this.scene, 0, 0, "hall")).setVisible(false);
    this.layer.add(echo);
    return echo;
  }

  private dim<T extends Picture>(echo: T) {
    return this.live ? echo : echo.setAlpha(PLAIN.alpha).setTint(PLAIN.tint);
  }

  private lay(echo: Picture, { x, y, originX, originY, flipX }: Picture, line: number) {
    echo.setOrigin(originX, 1 - originY).setFlip(flipX, true).setPosition(x, 2 * line - y);
  }

  private reflect({ image, span, afloat, depth }: Fixed) {
    const foot = project((span[0] + span[2]) / 2, (span[1] + span[3]) / 2);
    const slope = slopeOf(span);
    const line = foot.y + (afloat ? 0 : DROP);
    const left = image.x - foot.x;
    const near = foot.y - image.y - image.height;
    if (!this.isSeen([left, near, left + image.width, near + image.height], foot, line, slope)) return;
    const echo = this.dim(new Echo(this.scene, 0, 0, image.texture.key, image.frame.name)).shear(slope, foot.x).setDepth(depth ?? image.depth);
    this.lay(echo, image, line);
    this.layer.add(echo);
    if (depth === null) this.sorted.push({ echo, image });
  }

  private isSeen([left, near, right, far]: Box, foot: Spot, line: number, slope: number) {
    const start = 2 * line - foot.y;
    for (let u = left + PROBE / 2; u < right; u += PROBE) {
      for (let v = near + PROBE / 2; v < far; v += PROBE) if (this.isOpen(foot.x + u, start + v + slope * u)) return true;
    }
    return false;
  }

  private isOpen(x: number, y: number) {
    return this.kindAt(unproject(x, y - DROP)) === LAKE && this.kindAt(unproject(x, y)) === LAKE;
  }

  private kindAt(spot: Spot) {
    return this.map.kinds[this.indexOf(spot)] ?? LAND;
  }

  private indexOf({ x, y }: Spot) {
    const { wide, tall } = this.map;
    const [i, j] = [Math.floor(x / FINE), Math.floor(y / FINE)];
    return i >= 0 && j >= 0 && i < wide && j < tall ? j * wide + i : -1;
  }

  private extent() {
    const { wide, kinds } = this.map;
    const spots: Spot[] = [];
    kinds.forEach((kind, k) => {
      if (kind === LAKE) spots.push(project((k % wide) * FINE, Math.floor(k / wide) * FINE));
    });
    const xs = spots.map(({ x }) => x).sort((a, b) => a - b);
    const ys = spots.map(({ y }) => y).sort((a, b) => a - b);
    const [left, top] = [xs[0] - CELL, ys[0]];
    return new Phaser.Geom.Rectangle(left, top, xs.at(-1)! + CELL - left, ys.at(-1)! + CELL * 2 - top);
  }
}
