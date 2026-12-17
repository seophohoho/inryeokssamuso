import type * as Phaser from "phaser";
import { project, unproject, type Spot } from "./room";

const FIRST = 3;
const LARGEST = 6;
const SETTLE = 140;
const ZOOM_EASE = 55;
const FOCUS_EASE = 110;
const GLIDE_EASE = 220;
const AXES = ["x", "y"] as const;

interface Bounds {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

const clamp = (v: number, low: number, high: number) => Math.max(low, Math.min(high, v));
const fade = (ms: number, ease: number) => Math.exp(-ms / ease);
const still = () => ({ x: 0, y: 0 });

export class View {
  held = false;
  focus: (() => Spot) | null;
  private zoom = FIRST;
  private goal = FIRST;
  private center: Spot;
  private drift = still();
  private speed = still();
  private anchor: { world: Spot; screen: Spot } | null = null;
  private gesture: { start: number; last: number } | null = null;
  private readonly middle: Spot;
  private readonly levels: number[];

  constructor(
    private readonly camera: Phaser.Cameras.Scene2D.Camera,
    private readonly bounds: Bounds,
    focus: () => Spot,
  ) {
    camera.setRoundPixels(false);
    const { left, right, top, bottom } = bounds;
    const whole = Math.min(camera.width / (right - left), camera.height / (bottom - top));
    this.middle = { x: camera.width / 2, y: camera.height / 2 };
    this.levels = [whole, ...Array.from({ length: LARGEST }, (_, i) => i + 1).filter((z) => z > whole)];
    this.focus = focus;
    this.center = this.framed(focus());
  }

  toWorld(p: Spot): Spot {
    return { x: this.center.x + (p.x - this.middle.x) / this.zoom, y: this.center.y + (p.y - this.middle.y) / this.zoom };
  }

  toScreen(p: Spot): Spot {
    return { x: this.middle.x + (p.x - this.center.x) * this.zoom, y: this.middle.y + (p.y - this.center.y) * this.zoom };
  }

  private framed(p: Spot): Spot {
    const fit = (v: number, low: number, high: number, size: number) => {
      const a = low + size / 2;
      const b = high - size / 2;
      return a > b ? (a + b) / 2 : clamp(v, a, b);
    };
    const { left, right, top, bottom } = this.bounds;
    return {
      x: fit(p.x, left, right, this.camera.width / this.zoom),
      y: fit(p.y, top, bottom, this.camera.height / this.zoom),
    };
  }

  private onFloor(p: Spot): Spot {
    const floor = unproject(p.x, p.y);
    return project(clamp(floor.x, 0, this.bounds.right), clamp(floor.y, 0, -this.bounds.left));
  }

  lookAt(focus: () => Spot) {
    if (this.focus === focus) return;
    const to = this.framed(focus());
    this.focus = focus;
    this.anchor = null;
    this.speed = still();
    this.drift = { x: this.center.x - to.x, y: this.center.y - to.y };
  }

  release() {
    this.focus = null;
    this.anchor = null;
    this.speed = still();
  }

  drag(dx: number, dy: number) {
    this.release();
    this.center = this.onFloor({ x: this.center.x - dx / this.zoom, y: this.center.y - dy / this.zoom });
  }

  fling(speed: Spot) {
    this.speed = { x: -speed.x / this.zoom, y: -speed.y / this.zoom };
  }

  zoomBy(factor: number, point: Spot | null, from = point) {
    this.gesture = { start: this.gesture?.start ?? this.goal, last: performance.now() };
    this.goal = clamp(this.goal * factor, this.levels[0], LARGEST);
    if (!point || !from) return;
    const world = this.toWorld(from);
    this.release();
    this.anchor = { world, screen: point };
  }

  showAll() {
    const { left, right, top, bottom } = this.bounds;
    const spot = { x: (left + right) / 2, y: (top + bottom) / 2 };
    this.gesture = null;
    this.goal = this.levels[0];
    this.lookAt(() => spot);
  }

  showPlayer(focus: () => Spot) {
    this.gesture = null;
    this.goal = Math.max(this.goal, FIRST);
    this.lookAt(focus);
  }

  private settle(start: number) {
    const { levels, goal } = this;
    this.gesture = null;
    if (goal > start) this.goal = levels.find((z) => z > start && z >= goal - 0.15) ?? LARGEST;
    else if (goal < start) this.goal = levels.filter((z) => z < start && z <= goal + 0.15).pop() ?? levels[0];
  }

  update(ms: number) {
    if (this.gesture && !this.held && performance.now() - this.gesture.last > SETTLE) this.settle(this.gesture.start);
    this.zoom = this.goal + (this.zoom - this.goal) * fade(ms, ZOOM_EASE);
    if (Math.abs(this.zoom - this.goal) < 0.004) this.zoom = this.goal;

    if (this.focus) {
      const to = this.framed(this.focus());
      for (const axis of AXES) {
        this.drift[axis] *= fade(ms, FOCUS_EASE);
        if (Math.abs(this.drift[axis]) < 0.3) this.drift[axis] = 0;
        this.center[axis] = to[axis] + this.drift[axis];
      }
    } else {
      for (const axis of AXES) {
        this.center[axis] += this.speed[axis] * ms;
        this.speed[axis] *= fade(ms, GLIDE_EASE);
        if (this.anchor) this.center[axis] = this.anchor.world[axis] - (this.anchor.screen[axis] - this.middle[axis]) / this.zoom;
      }
      this.center = this.onFloor(this.center);
      if (!this.gesture && this.zoom === this.goal) this.anchor = null;
    }
    this.apply();
  }

  private apply() {
    const at = { ...this.center };
    if (this.zoom === this.goal) {
      for (const axis of AXES) at[axis] = (this.middle[axis] - Math.round(this.middle[axis] - at[axis] * this.zoom)) / this.zoom;
    }
    this.camera.setZoom(this.zoom).setScroll(at.x - this.camera.width / 2, at.y - this.camera.height / 2);
  }
}
