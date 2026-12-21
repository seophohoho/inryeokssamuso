import * as Phaser from "phaser";
import { WIDTH } from "../size";
import { text } from "./flow";
import { Skin } from "./skin";
import { SIZE, ceil3 } from "./theme";

const GAP = 9;

export function hintOver(target: Phaser.GameObjects.Image, box: Phaser.GameObjects.Container, words: string, gap = GAP) {
  const { scene } = target;
  let hint: Phaser.GameObjects.Container | null = null;
  const hide = () => {
    hint?.destroy();
    hint = null;
  };
  target.on("pointerover", () => {
    hide();
    const label = text(scene, words, { size: SIZE.small, bold: true });
    const wide = ceil3(label.width + 30);
    const tall = ceil3(label.height + 12);
    const { tx, ty } = target.getWorldTransformMatrix();
    const x = Phaser.Math.Clamp(Math.round(tx + (target.displayWidth - wide) / 2), GAP, WIDTH - wide - GAP);
    hint = new Phaser.GameObjects.Container(scene, x, Math.max(0, ty - tall - gap), [
      new Skin(scene, "field", wide, tall),
      label.setPosition(15, 6),
    ]);
    box.add(hint);
  });
  target.on("pointerout", hide);
  target.on("pointerdown", hide);
  target.on("destroy", hide);
}
