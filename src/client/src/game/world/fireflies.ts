import * as Phaser from "phaser";
import { project, type Room, type Spot } from "@shared/logic/room";
import { DROP } from "./ripples";
import { bright } from "./tint";

const KEY = "firefly";
const SIZE = 17;
const RINGS = [[8, "#a8d84a", 0.16], [6.2, "#b6e452", 0.3], [4.3, "#d2f26a", 0.5], [2.3, "#f0ff9e", 1], [1.2, "#ffffe6", 1]] as const;
const HAUNTS = [[/_(reeds|irises)_/, 3], [/_(bush|azalea|willow)_/, 2], [/_(cherry|maple|pine|linden|zelkova)_/, 1]] as const;
const LIT = 0.55;
const REFLECTED = 0.45;
const MARGIN = 40;

interface Fly {
  image: Phaser.GameObjects.Image;
  echo: Phaser.GameObjects.Image | null;
  foot: Spot;
  seed: number;
  period: number;
}

function hash(a: number, b: number) {
  let n = (Math.imul(Math.floor(a * 1000), 374761393) + Math.imul(Math.floor(b), 668265263)) | 0;
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

function texture(scene: Phaser.Scene) {
  if (scene.textures.exists(KEY)) return;
  const sheet = scene.textures.createCanvas(KEY, SIZE, SIZE)!;
  const { context } = sheet;
  const middle = (SIZE - 1) / 2;
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const ring = RINGS.filter(([radius]) => Math.hypot(x - middle, y - middle) <= radius).pop();
      if (!ring) continue;
      context.globalAlpha = ring[2];
      context.fillStyle = ring[1];
      context.fillRect(x, y, 1, 1);
    }
  }
  sheet.refresh();
}

export class Fireflies {
  private readonly flies: Fly[] = [];
  private readonly still = window.matchMedia("(prefers-reduced-motion: reduce)");

  constructor(scene: Phaser.Scene, { layers }: Room, over: number, under: number) {
    texture(scene);
    const add = (depth: number) => scene.add.image(0, 0, KEY).setBlendMode(bright(scene)).setDepth(depth).setVisible(false);
    for (const { name: layer, things } of layers) {
      for (const { piece, x, y } of things) {
        const foot = project(x, y);
        const count = HAUNTS.find(([name]) => name.test(piece.name))?.[1] ?? 0;
        for (let i = 0; i < count; i++) {
          const seed = hash(foot.x + foot.y * 7, i + 1);
          this.flies.push({ image: add(over), echo: layer === "water_deco" ? add(under) : null, foot, seed, period: 3600 + seed * 3200 });
        }
      }
    }
  }

  update(camera: Phaser.Cameras.Scene2D.Camera, night: number, now: number) {
    const x = camera.scrollX + camera.width / 2;
    const y = camera.scrollY + camera.height / 2;
    const wide = camera.width / 2 / camera.zoom + MARGIN;
    const tall = camera.height / 2 / camera.zoom + MARGIN * 2;
    for (const fly of this.flies) {
      const { foot } = fly;
      const isNear = night > 0 && Math.abs(foot.x - x) < wide && Math.abs(foot.y - y) < tall;
      if (isNear) this.move(fly, night, now);
      else if (fly.image.visible) this.hide(fly);
    }
  }

  private hide({ image, echo }: Fly) {
    image.setVisible(false);
    echo?.setVisible(false);
  }

  private move(fly: Fly, night: number, now: number) {
    const { image, echo, foot, seed, period } = fly;
    const at = now / period + seed * 97;
    const turn = Math.floor(at);
    const phase = at - turn;
    if (phase > LIT) return this.hide(fly);
    const shine = Math.sin((phase / LIT) * Math.PI);
    const roam = (salt: number) => hash(seed, (this.still.matches ? 0 : turn) * 13 + salt) * 2 - 1;
    const drift = this.still.matches ? 0 : phase / LIT;
    const swing = Math.sin((drift + seed) * Math.PI * 2);
    const x = Math.round(foot.x + roam(1) * 34 + roam(2) * 22 * drift + swing * 4);
    const up = Math.round(18 + roam(3) * 12 + 14 * drift + swing * 3);
    const y = foot.y - 8 + roam(4) * 8;
    const alpha = Math.min(1, shine * 1.6) * night;
    image.setPosition(x, Math.round(y - up)).setAlpha(alpha).setVisible(true);
    echo?.setPosition(x, Math.round(y + 2 * DROP + up)).setAlpha(alpha * REFLECTED).setVisible(true);
  }
}
