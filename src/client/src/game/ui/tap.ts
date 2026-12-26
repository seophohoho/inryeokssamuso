import type * as Phaser from "phaser";
import { click } from "../sounds";
import { closeField } from "./field";

const SLOP = 14;

export function onTap(target: Phaser.GameObjects.GameObject, done: (pointer: Phaser.Input.Pointer) => void, isQuiet = () => false) {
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
    if (!isQuiet()) click(target.scene);
    closeField();
    done(pointer);
  });
  return target;
}
