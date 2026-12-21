import { project, unproject } from './room.js';

const LARGEST = 6;
const SETTLE = 140;
const ZOOM_EASE = 55;
const FOCUS_EASE = 110;
const GLIDE_EASE = 220;

const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const fade = (ms, ease) => Math.exp(-ms / ease);

export class View {
  constructor(camera, bounds, focus) {
    this.camera = camera.setRoundPixels(false);
    this.bounds = bounds;
    this.focus = focus;
    this.zoom = clamp(Math.round(camera.height / 420), 1, 3);
    this.goal = this.zoom;
    this.center = this.framed(focus());
    this.drift = { x: 0, y: 0 };
    this.speed = { x: 0, y: 0 };
    this.anchor = null;
    this.gesture = null;
    this.held = false;
  }

  get middle() {
    return { x: Math.floor(this.camera.width / 2 + 0.5), y: Math.floor(this.camera.height / 2 + 0.5) };
  }

  get levels() {
    const { left, right, top, bottom } = this.bounds;
    const whole = Math.min(this.camera.width / (right - left), this.camera.height / (bottom - top));
    const steps = Array.from({ length: LARGEST }, (_, i) => i + 1);
    return whole < 1 ? [whole, ...steps] : steps;
  }

  toWorld(p) {
    return { x: this.center.x + (p.x - this.middle.x) / this.zoom, y: this.center.y + (p.y - this.middle.y) / this.zoom };
  }

  toScreen(p) {
    return { x: this.middle.x + (p.x - this.center.x) * this.zoom, y: this.middle.y + (p.y - this.center.y) * this.zoom };
  }

  framed(p) {
    const fit = (v, low, high, size) => {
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

  onFloor(p) {
    const floor = unproject(p.x, p.y);
    return project(clamp(floor.x, 0, this.bounds.right), clamp(floor.y, 0, -this.bounds.left));
  }

  lookAt(focus) {
    if (this.focus === focus) return;
    const to = this.framed(focus());
    this.focus = focus;
    this.anchor = null;
    this.speed = { x: 0, y: 0 };
    this.drift = { x: this.center.x - to.x, y: this.center.y - to.y };
  }

  release() {
    this.focus = null;
    this.anchor = null;
    this.speed = { x: 0, y: 0 };
  }

  drag(dx, dy) {
    this.release();
    this.center = this.onFloor({ x: this.center.x - dx / this.zoom, y: this.center.y - dy / this.zoom });
  }

  fling(speed) {
    this.speed = { x: -speed.x / this.zoom, y: -speed.y / this.zoom };
  }

  zoomBy(factor, point, from = point) {
    this.gesture = { start: this.gesture?.start ?? this.goal, last: performance.now() };
    this.goal = clamp(this.goal * factor, this.levels[0], LARGEST);
    if (!point) return;
    const world = this.toWorld(from);
    this.release();
    this.anchor = { world, screen: point };
  }

  showAll() {
    const { left, right, top, bottom } = this.bounds;
    this.gesture = null;
    this.goal = this.levels.findLast(z => (right - left) * z <= this.camera.width && (bottom - top) * z <= this.camera.height)
      ?? this.levels[0];
    const spot = { x: (left + right) / 2, y: (top + bottom) / 2 };
    this.lookAt(() => spot);
  }

  settle() {
    const { start } = this.gesture;
    const { levels, goal } = this;
    this.gesture = null;
    if (goal > start) this.goal = levels.find(z => z > start && z >= goal - 0.15) ?? LARGEST;
    else if (goal < start) this.goal = levels.findLast(z => z < start && z <= goal + 0.15) ?? levels[0];
  }

  update(ms) {
    if (this.gesture && !this.held && performance.now() - this.gesture.last > SETTLE) this.settle();
    this.goal = Math.max(this.goal, this.levels[0]);
    this.zoom = this.goal + (this.zoom - this.goal) * fade(ms, ZOOM_EASE);
    if (Math.abs(this.zoom - this.goal) < 0.004) this.zoom = this.goal;

    if (this.focus) {
      const to = this.framed(this.focus());
      for (const axis of ['x', 'y']) {
        this.drift[axis] *= fade(ms, FOCUS_EASE);
        if (Math.abs(this.drift[axis]) < 0.3) this.drift[axis] = 0;
        this.center[axis] = to[axis] + this.drift[axis];
      }
    } else {
      for (const axis of ['x', 'y']) {
        this.center[axis] += this.speed[axis] * ms;
        this.speed[axis] *= fade(ms, GLIDE_EASE);
        if (this.anchor) this.center[axis] = this.anchor.world[axis] - (this.anchor.screen[axis] - this.middle[axis]) / this.zoom;
      }
      this.center = this.onFloor(this.center);
      if (!this.gesture && this.zoom === this.goal) this.anchor = null;
    }
    this.apply();
  }

  apply() {
    const at = { ...this.center };
    if (this.zoom === this.goal) {
      for (const axis of ['x', 'y']) at[axis] = (this.middle[axis] - Math.round(this.middle[axis] - at[axis] * this.zoom)) / this.zoom;
    }
    this.camera.setZoom(this.zoom).setScroll(at.x - this.camera.width / 2, at.y - this.camera.height / 2);
  }
}
