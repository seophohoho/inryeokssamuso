import * as Phaser from "phaser";
import type { Season } from "./season";

const SPREAD = 8000;
const PASSES = 10;
const GRAIN = 64;
const RGB = 0xffffff;
const HIDDEN = -1;

export type Attire = Season | "snow" | "winter_snow";

interface Rule {
  frames: string;
  hidden?: boolean;
  colors?: Record<string, string | null>;
}

export type SeasonsFile = Partial<Record<Attire, Rule[]>>;

type Swap = Map<number, number> | typeof HIDDEN | null;

const packed = (hex: string) => parseInt(hex.slice(4, 6) + hex.slice(2, 4) + hex.slice(0, 2), 16);

const grain = Float32Array.from({ length: GRAIN * GRAIN }, () => Math.random());

class Painter {
  private readonly frames: Phaser.Textures.Frame[];
  private readonly swaps = new Map<string, Swap>();
  private context: CanvasRenderingContext2D | null = null;
  private original: CanvasImageSource | null = null;
  private from: Attire | null = null;
  private worn: Attire | null = null;
  private at = 0;
  private turning = false;

  constructor(
    private readonly texture: Phaser.Textures.Texture,
    private readonly rules: SeasonsFile,
  ) {
    const any = Object.values(rules).flatMap((listed) => listed.map(({ frames }) => new RegExp(frames)));
    this.frames = Object.values(texture.frames as Record<string, Phaser.Textures.Frame>).filter(({ name }) => any.some((rule) => rule.test(name)));
  }

  wear(attire: Attire, atOnce: boolean) {
    if (attire !== this.worn) {
      this.from = this.worn;
      this.worn = attire;
      this.at = 0;
      this.turning = true;
      this.open();
    }
    if (!atOnce || !this.turning) return;
    for (const frame of this.frames) this.paint(frame, 1);
    this.turning = false;
    this.send();
  }

  update(ms: number) {
    if (!this.turning) return;
    const { length } = this.frames;
    const end = Math.min(length * PASSES, this.at + Math.ceil((length * PASSES * ms) / SPREAD));
    for (; this.at < end; this.at++) {
      const frame = this.frames[this.at % length];
      this.send(frame, this.paint(frame, (Math.floor(this.at / length) + 1) / PASSES));
    }
    this.turning = this.at < length * PASSES;
  }

  private get source() {
    return this.texture.source[0];
  }

  private open() {
    if (this.context) return;
    const { source } = this;
    const canvas = document.createElement("canvas");
    canvas.width = source.width;
    canvas.height = source.height;
    this.context = canvas.getContext("2d", { willReadFrequently: true })!;
    this.original = source.image as CanvasImageSource;
    this.context.drawImage(this.original, 0, 0);
    source.image = canvas;
    source.isCanvas = true;
    if (source.glTexture) source.glTexture.pixels = canvas;
  }

  private paint({ name, cutX, cutY, cutWidth, cutHeight }: Phaser.Textures.Frame, share: number) {
    const context = this.context!;
    context.clearRect(cutX, cutY, cutWidth, cutHeight);
    context.drawImage(this.original!, cutX, cutY, cutWidth, cutHeight, cutX, cutY, cutWidth, cutHeight);
    const image = context.getImageData(cutX, cutY, cutWidth, cutHeight);
    const pixels = new Uint32Array(image.data.buffer);
    const before = this.swapOf(this.from, name);
    const after = this.swapOf(this.worn, name);
    for (let i = 0; i < pixels.length; i++) {
      const spot = (Math.floor(i / cutWidth) % GRAIN) * GRAIN + ((i % cutWidth) % GRAIN);
      const swap = grain[spot] < share ? after : before;
      const to = swap === HIDDEN ? HIDDEN : swap?.get(pixels[i] & RGB);
      if (to !== undefined) pixels[i] = to === HIDDEN ? 0 : (pixels[i] & ~RGB) | to;
    }
    context.putImageData(image, cutX, cutY);
    return image;
  }

  private swapOf(attire: Attire | null, name: string): Swap {
    if (!attire) return null;
    const rules = (this.rules[attire] ?? []).filter(({ frames }) => new RegExp(frames).test(name));
    if (!rules.length) return null;
    if (rules.some(({ hidden }) => hidden)) return HIDDEN;
    const key = [attire, ...rules.map(({ frames }) => frames)].join("\n");
    const known = this.swaps.get(key);
    if (known) return known;
    const swap = new Map(rules.flatMap(({ colors }) => Object.entries(colors ?? {}).map(([from, to]) => [packed(from), to === null ? HIDDEN : packed(to)] as const)));
    this.swaps.set(key, swap);
    return swap;
  }

  private send(frame?: Phaser.Textures.Frame, image?: ImageData) {
    const { glTexture: held, renderer } = this.source;
    if (!held) return;
    const { gl } = renderer as Phaser.Renderer.WebGL.WebGLRenderer;
    if (!frame || !image) {
      held.update(this.context!.canvas, held.width, held.height, held.flipY, held.wrapS, held.wrapT, held.minFilter, held.magFilter, held.format);
      return;
    }
    if (gl.isContextLost()) return;
    gl.activeTexture(gl.TEXTURE0);
    const bound = gl.getParameter(gl.TEXTURE_BINDING_2D) as WebGLTexture | null;
    gl.bindTexture(gl.TEXTURE_2D, held.webGLTexture);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, held.pma);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, held.flipY);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, frame.cutX, frame.cutY, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.bindTexture(gl.TEXTURE_2D, bound);
  }
}

const painters = new WeakMap<Phaser.Textures.Texture, Painter>();

export function foliageOf(texture: Phaser.Textures.Texture, rules: SeasonsFile) {
  const painter = painters.get(texture) ?? new Painter(texture, rules);
  painters.set(texture, painter);
  return painter;
}

export type Foliage = Painter;
