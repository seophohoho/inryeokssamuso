import * as Phaser from "phaser";
import type { Light, Spot } from "@shared/logic/room";
import { timeOfDay, type TimeOfDay } from "@/shared/timeOfDay";
import { bright, Tint, type Lamp, type Rgb } from "./tint";

const BACKDROP = 0x2e2e30;
const TURN = 2500;
const NEAR = 0.002;
const INDOORS = 0.3;
const TOP = 9000;

interface Mood {
  shade: Rgb;
  light: Rgb;
  glaze: Rgb;
  lamp: number;
  night: number;
}

const MOODS: Record<TimeOfDay, Mood> = {
  sunrise: { shade: [0.74, 0.66, 0.86], light: [1.06, 0.92, 0.84], glaze: [0.05, 0.015, 0.03], lamp: 0, night: 0 },
  day: { shade: [1, 1, 1], light: [1, 1, 1], glaze: [0, 0, 0], lamp: 0, night: 0 },
  sunset: { shade: [0.56, 0.42, 0.66], light: [1, 0.75, 0.57], glaze: [0.06, 0.01, 0.035], lamp: 0.6, night: 0 },
  night: { shade: [0.26, 0.34, 0.64], light: [0.38, 0.47, 0.8], glaze: [0, 0.004, 0.02], lamp: 1, night: 1 },
};

export interface Glow {
  image: Phaser.GameObjects.Image | null;
  light: Light | null;
  foot: Spot;
}

class Veil extends Phaser.GameObjects.Rectangle {
  renderCanvas(renderer: Phaser.Renderer.Canvas.CanvasRenderer, src: Veil) {
    const { currentContext: context } = renderer;
    context.save();
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.globalAlpha = 1;
    context.globalCompositeOperation = "multiply";
    context.fillStyle = Phaser.Display.Color.IntegerToColor(src.fillColor).rgba;
    context.fillRect(0, 0, renderer.width, renderer.height);
    context.restore();
  }
}

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const blend = (a: Rgb, b: Rgb, t: number) => a.map((v, i) => mix(v, b[i], t)) as Rgb;

function between(a: Mood, b: Mood, t: number): Mood {
  return { shade: blend(a.shade, b.shade, t), light: blend(a.light, b.light, t), glaze: blend(a.glaze, b.glaze, t), lamp: mix(a.lamp, b.lamp, t), night: mix(a.night, b.night, t) };
}

const listed = ({ shade, light, glaze, lamp, night }: Mood) => [...shade, ...light, ...glaze, lamp, night];
const isSame = (a: Mood, b: Mood) => listed(a).every((v, i) => Math.abs(v - listed(b)[i]) < NEAR);

export class Sky {
  private mood: Mood;
  private tint: Tint | null = null;
  private readonly veil: Veil | null = null;
  private readonly images: Phaser.GameObjects.Image[];
  private readonly lamps: Lamp[];

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly outdoor: boolean,
    private readonly fixed: TimeOfDay | null,
    glows: Glow[],
  ) {
    this.mood = this.goal();
    this.images = glows.flatMap(({ image }) => image ?? []);
    for (const image of this.images) image.setBlendMode(bright(scene));
    this.lamps = glows.flatMap(({ light, foot }) => (light ? { ...light, x: foot.x, y: foot.y - light.base } : []));
    const { cameras, events, renderer } = scene;
    cameras.main.setBackgroundColor(BACKDROP);
    if (renderer instanceof Phaser.Renderer.WebGL.WebGLRenderer) {
      renderer.pipelines.addPostPipeline(Tint.KEY, Tint);
      events.once(Phaser.Scenes.Events.SHUTDOWN, () => cameras.main?.resetPostPipeline());
    } else {
      this.veil = scene.add.existing(new Veil(scene, 0, 0, 1, 1, 0)).setScrollFactor(0).setDepth(TOP);
    }
    this.paint();
  }

  get time() {
    return this.fixed ?? timeOfDay();
  }

  get night() {
    return this.mood.night;
  }

  update(camera: Phaser.Cameras.Scene2D.Camera, ms: number) {
    const goal = this.goal();
    if (this.mood !== goal) {
      this.mood = isSame(this.mood, goal) ? goal : between(this.mood, goal, 1 - Math.exp(-ms / TURN));
      this.paint();
    }
    if (!this.tint) return;
    const x = camera.scrollX + camera.width / 2;
    const y = camera.scrollY + camera.height / 2;
    const wide = camera.width / 2 / camera.zoom;
    const tall = camera.height / 2 / camera.zoom;
    const lamps = this.lamps.filter((lamp) => Math.abs(lamp.x - x) < wide + lamp.reach && lamp.y - lamp.height - lamp.halo < y + tall && lamp.y + lamp.reach / 2 > y - tall);
    Object.assign(this.tint, { center: { x, y }, zoom: camera.zoom, lamps });
  }

  private goal() {
    return (this.outdoor ? MOODS : INSIDE)[this.time];
  }

  private paint() {
    const { shade, light, glaze, lamp } = this.mood;
    const main = this.scene.cameras.main;
    for (const image of this.images) image.setVisible(lamp > 0).setAlpha(lamp);
    const isPlain = isSame(this.mood, MOODS.day);
    if (this.veil) {
      const [r, g, b] = blend(shade, light, 0.5).map((v) => Math.round(Math.min(1, v) * 255));
      this.veil.setVisible(!isPlain).setFillStyle(Phaser.Display.Color.GetColor(r, g, b));
      return;
    }
    if (isPlain) {
      if (this.tint) main.resetPostPipeline();
      this.tint = null;
      return;
    }
    if (!this.tint) {
      main.setPostPipeline(Tint.KEY);
      this.tint = main.postPipelines[0] as Tint;
    }
    Object.assign(this.tint, { shade, light, glaze, power: this.outdoor ? lamp : 0 });
  }
}

const INSIDE = Object.fromEntries(Object.entries(MOODS).map(([time, mood]) => [time, { ...between(MOODS.day, mood, INDOORS), night: 0 }])) as Record<TimeOfDay, Mood>;
