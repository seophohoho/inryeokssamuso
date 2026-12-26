import type * as Phaser from "phaser";
import type { Spot } from "@shared/logic/room";
import { outline, text } from "../ui/flow";
import { CREAM, SIZE } from "../ui/theme";

export class NameTag {
  private readonly words: Phaser.GameObjects.Text;

  constructor(scene: Phaser.Scene, frame: Phaser.GameObjects.Container) {
    this.words = outline(text(scene, "", { size: SIZE.small, color: CREAM }));
    frame.add(this.words.setVisible(false));
  }

  get height() {
    return this.words.visible ? this.words.displayHeight : 0;
  }

  rename(name: string) {
    if (name !== this.words.text) this.words.setText(name);
    this.words.setVisible(name !== "");
  }

  follow({ x, y }: Spot) {
    this.words.setPosition(Math.round(x - this.words.displayWidth / 2), Math.round(y - this.words.displayHeight));
  }

  destroy() {
    this.words.destroy();
  }
}
