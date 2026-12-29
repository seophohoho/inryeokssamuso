import * as Phaser from "phaser";
import { WIDTH } from "../size";
import { text } from "./flow";
import { Skin } from "./skin";
import { SIZE, SOFT, ceil3 } from "./theme";

const GAP = 9;
const LINE = 3;
const CURSOR = 21;

export function hintOver(target: Phaser.GameObjects.Image, box: Phaser.GameObjects.Container, words: string | (() => string), { gap = GAP, more = "", follow = false } = {}) {
  const { scene } = target;
  let hint: Phaser.GameObjects.Container | null = null;
  const hide = () => {
    hint?.destroy();
    hint = null;
  };
  const chase = ({ x, y, wasTouch }: Phaser.Input.Pointer) => {
    if (!hint || wasTouch) return;
    const { displayScale } = scene.scale;
    hint.setPosition(Math.round(Math.min(x, WIDTH - hint.width - GAP)), Math.round(y + CURSOR * displayScale.y));
  };
  target.on("pointerover", (pointer: Phaser.Input.Pointer) => {
    hide();
    const label = text(scene, typeof words === "string" ? words : words(), { size: more ? SIZE.body : SIZE.small, bold: true }).setPosition(15, 6);
    const lines = [label];
    if (more) lines.push(text(scene, more, { size: SIZE.small, color: SOFT }).setPosition(15, label.y + label.height + LINE));
    const last = lines[lines.length - 1];
    const wide = ceil3(Math.max(...lines.map(({ width }) => width)) + 30);
    const tall = ceil3(last.y + last.height + 6);
    const { tx, ty } = target.getWorldTransformMatrix();
    const x = Phaser.Math.Clamp(Math.round(tx + (target.displayWidth - wide) / 2), GAP, WIDTH - wide - GAP);
    const y = Math.max(0, ty - tall - gap);
    hint = new Phaser.GameObjects.Container(scene, x, y, [
      new Skin(scene, "field", wide, tall),
      ...lines,
    ]).setSize(wide, tall);
    if (follow) chase(pointer);
    box.add(hint);
  });
  if (follow) target.on("pointermove", chase);
  target.on("pointerout", hide);
  target.on("pointerdown", hide);
  target.on("destroy", hide);
}
