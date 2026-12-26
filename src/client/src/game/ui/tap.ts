import type * as Phaser from "phaser";
import { cue, type Effect } from "../sounds";
import { closeField } from "./field";

const SLOP = 14;

export function onTap(target: Phaser.GameObjects.GameObject, done: (pointer: Phaser.Input.Pointer) => void, sound: () => Effect | null = () => "ui_pick") {
  target.setInteractive({ useHandCursor: true });
  let held: number | null = null;
  target.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
    held = pointer.leftButtonDown() || pointer.wasTouch ? pointer.id : null;
  });
  target.on("pointerout", () => {
    held = null;
  });
  target.on("pointerup", (pointer: Phaser.Input.Pointer) => {
    if (held !== pointer.id || pointer.getDistance() > SLOP) return;
    held = null;
    const name = sound();
    if (name) cue(target.scene, name);
    closeField();
    done(pointer);
  });
  return target;
}
