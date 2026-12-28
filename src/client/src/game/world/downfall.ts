import * as Phaser from "phaser";
import type { Sort } from "./weather";

const TURN = 2500;
const SLANT = 0.2;
const SWAY = { ms: 5200, px: 9 };

type Kind = "rain" | "snow";

interface Pattern {
  size: number;
  count: number;
  long: number;
  speed: number;
  alpha: number;
}

const PATTERNS: Record<Kind, Pattern[]> = {
  rain: [
    { size: 256, count: 44, long: 7, speed: 400, alpha: 0.3 },
    { size: 256, count: 30, long: 11, speed: 540, alpha: 0.42 },
    { size: 256, count: 16, long: 16, speed: 700, alpha: 0.55 },
  ],
  snow: [
    { size: 512, count: 330, long: 1, speed: 26, alpha: 0.75 },
    { size: 512, count: 190, long: 2, speed: 40, alpha: 0.9 },
    { size: 512, count: 80, long: 3, speed: 58, alpha: 1 },
  ],
};
const COLORS: Record<Kind, string> = { rain: "#d5e6ef", snow: "#ffffff" };
const SHADE = "#9fb2c8";
const FALLING: Partial<Record<Sort, { kind: Kind; speed: number; alpha: number }>> = {
  rain: { kind: "rain", speed: 1, alpha: 1 },
  storm: { kind: "rain", speed: 1.35, alpha: 1.5 },
  snow: { kind: "snow", speed: 1, alpha: 1 },
};

interface Sheet {
  kind: Kind;
  pattern: Pattern;
  image: Phaser.GameObjects.TileSprite;
  phase: number;
  fallen: number;
}

const wrapped = (value: number, size: number) => ((Math.floor(value) % size) + size) % size;

function texture(scene: Phaser.Scene, kind: Kind, n: number, { size, count, long }: Pattern) {
  const key = `${kind}_${n}`;
  if (scene.textures.exists(key)) return key;
  const sheet = scene.textures.createCanvas(key, size, size)!;
  const { context } = sheet;
  const random = new Phaser.Math.RandomDataGenerator([key]);
  const dot = (x: number, y: number, color = COLORS[kind]) => {
    context.fillStyle = color;
    context.fillRect(wrapped(x, size), wrapped(y, size), 1, 1);
  };
  for (let i = 0; i < count; i++) {
    const x = random.between(0, size - 1);
    const y = random.between(0, size - 1);
    if (kind === "rain") {
      for (let k = 0; k < long; k++) dot(x - k * SLANT, y + k);
      continue;
    }
    if (long > 1) for (let u = 0; u < long; u++) dot(x + u, y + long - (long > 2 && u !== 1 ? 1 : 0), SHADE);
    for (let v = 0; v < long; v++) {
      for (let u = 0; u < long; u++) if (long < 3 || u === 1 || v === 1) dot(x + u, y + v);
    }
  }
  sheet.refresh();
  return key;
}

export const isFalling = (kind: Sort | undefined) => !!kind && kind in FALLING;

export class Downfall {
  private readonly sheets: Sheet[] = [];
  private readonly levels: Record<Kind, number> = { rain: 0, snow: 0 };
  private readonly still = window.matchMedia("(prefers-reduced-motion: reduce)");
  private speed = 1;
  private at = 0;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly depth: number,
    weather: Sort | undefined,
  ) {
    const falling = weather && FALLING[weather];
    if (falling) this.levels[falling.kind] = falling.alpha;
  }

  update(camera: Phaser.Cameras.Scene2D.Camera, weather: Sort | undefined, ms: number) {
    const falling = this.still.matches ? undefined : weather && FALLING[weather];
    if (falling) {
      this.speed = falling.speed;
      this.prepare(falling.kind);
    }
    this.at += ms;
    for (const kind of ["rain", "snow"] as const) {
      const goal = falling?.kind === kind ? falling.alpha : 0;
      const step = ms / TURN;
      this.levels[kind] += Phaser.Math.Clamp(goal - this.levels[kind], -step, step);
    }
    const wide = Math.ceil(camera.width / camera.zoom) + 2;
    const tall = Math.ceil(camera.height / camera.zoom) + 2;
    const left = Math.floor(camera.scrollX + (camera.width - wide) / 2);
    const top = Math.floor(camera.scrollY + (camera.height - tall) / 2);
    for (const sheet of this.sheets) {
      const { image, kind, pattern, phase } = sheet;
      const level = this.levels[kind];
      image.setVisible(level > 0);
      if (level <= 0) continue;
      sheet.fallen = (sheet.fallen + (pattern.speed * this.speed * ms) / 1000) % (pattern.size / SLANT);
      const aside = kind === "rain" ? -sheet.fallen * SLANT : Math.sin((this.at / SWAY.ms + phase) * Math.PI * 2) * SWAY.px;
      image.setPosition(left, top).setSize(wide, tall).setAlpha(Math.min(1, pattern.alpha * level));
      image.setTilePosition(wrapped(left - aside, pattern.size), wrapped(top - sheet.fallen, pattern.size));
    }
  }

  private prepare(kind: Kind) {
    if (this.sheets.some((sheet) => sheet.kind === kind)) return;
    const { renderer } = this.scene;
    PATTERNS[kind].forEach((pattern, n) => {
      const image = this.scene.add.tileSprite(0, 0, 1, 1, texture(this.scene, kind, n, pattern)).setOrigin(0).setDepth(this.depth);
      if (renderer instanceof Phaser.Renderer.WebGL.WebGLRenderer) renderer.setTextureFilter(image.fillPattern as unknown as Phaser.Renderer.WebGL.Wrappers.WebGLTextureWrapper, 1);
      this.sheets.push({ kind, pattern, image, phase: n / 3, fallen: 0 });
    });
  }
}
