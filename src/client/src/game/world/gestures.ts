import type * as Phaser from "phaser";
import type { Spot } from "@shared/logic/room";

const SLOP = 7;
const PAUSE = 60;
const LINE = 16;
const PAGE = 800;

interface Gestures {
  hold(): void;
  drag(dx: number, dy: number): void;
  drop(speed: Spot): void;
  pinch(factor: number, now: Spot, before: Spot): void;
  wheel(factor: number, p: Spot): void;
  tap(p: Spot): void;
}

type Pointer = Phaser.Input.Pointer;

const span = (a: Spot, b: Spot) => Math.hypot(a.x - b.x, a.y - b.y);
const between = (a: Spot, b: Spot) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const spot = ({ x, y }: Spot) => ({ x, y });

export function listen(scene: Phaser.Scene, on: Gestures) {
  const held = new Map<Pointer, Spot>();
  let start: Spot | null = null;
  let left = true;
  let dragged = false;
  let moved = 0;
  let speed = { x: 0, y: 0 };

  const down = (pointer: Pointer) => {
    if (!pointer.wasTouch && pointer.button > 1) return;
    if (!held.size) {
      start = spot(pointer);
      left = pointer.wasTouch || pointer.button === 0;
      dragged = false;
      speed = { x: 0, y: 0 };
      on.hold();
    } else {
      dragged = true;
    }
    held.set(pointer, spot(pointer));
  };

  const move = (pointer: Pointer) => {
    const p = spot(pointer);
    const last = held.get(pointer);
    if (!last || !start) return;
    const now = performance.now();
    const before = [...held.values()];
    if (held.size === 1 && !dragged) {
      if (span(p, start) < SLOP) return;
      dragged = true;
      moved = now;
    }
    held.set(pointer, p);
    if (held.size === 1) {
      const ms = Math.max(1, now - moved);
      speed = { x: speed.x * 0.6 + ((p.x - last.x) / ms) * 0.4, y: speed.y * 0.6 + ((p.y - last.y) / ms) * 0.4 };
      moved = now;
      on.drag(p.x - last.x, p.y - last.y);
    } else if (held.size === 2) {
      const [a, b] = held.values();
      on.pinch(span(a, b) / Math.max(1, span(before[0], before[1])), between(a, b), between(before[0], before[1]));
    }
  };

  const end = (pointer: Pointer, inside: boolean) => {
    if (!held.delete(pointer) || held.size) return;
    const quick = performance.now() - moved < PAUSE;
    on.drop(dragged && quick ? speed : { x: 0, y: 0 });
    if (!dragged && inside && left && start) on.tap(start);
  };

  const wheel = (pointer: Pointer, _over: unknown, dx: number, dy: number) => {
    const { deltaMode, ctrlKey, shiftKey } = pointer.event as WheelEvent;
    const unit = [1, LINE, PAGE][deltaMode];
    const x = dx * unit;
    const y = dy * unit;
    if (ctrlKey) on.wheel(Math.exp(-y * 0.01), spot(pointer));
    else if (shiftKey || Math.abs(x) > Math.abs(y)) on.drag(-(x || y), 0);
    else on.wheel(Math.exp(-y * 0.0022), spot(pointer));
  };

  scene.input.on("pointerdown", down);
  scene.input.on("pointermove", move);
  scene.input.on("pointerup", (pointer: Pointer) => end(pointer, true));
  scene.input.on("pointerupoutside", (pointer: Pointer) => end(pointer, false));
  scene.input.on("wheel", wheel);
  return () => {
    for (const pointer of held.keys()) if (!pointer.isDown) end(pointer, false);
  };
}
