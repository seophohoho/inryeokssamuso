import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { closeField } from "../ui/field";
import { text } from "../ui/flow";
import { dropSkins } from "../ui/skin";
import { CREAM, SIZE } from "../ui/theme";

const WIDE = 240;
const TALL = 60;
const GAP = 24;

export interface Cover {
  words?: string;
  button?: { label: string; done: () => void };
}

export class CurtainScene extends Phaser.Scene {
  private cover: Cover | null = null;

  constructor() {
    super("curtain");
  }

  show(from: Phaser.Scene, cover: Cover) {
    this.cover = cover;
    from.scene.launch("curtain");
  }

  hide() {
    this.cover = null;
    this.scene.stop();
  }

  create() {
    if (!this.cover) return;
    const { words = "", button } = this.cover;
    closeField();
    this.add.rectangle(0, 0, WIDTH, HEIGHT, 0x000000).setOrigin(0).setInteractive({ cursor: "default" });
    const label = this.add.existing(text(this, words, { size: SIZE.body, color: CREAM, bold: true }));
    label.setPosition(Math.round((WIDTH - label.width) / 2), Math.round(HEIGHT / 2 - label.height - GAP));
    if (button) {
      const made = new Button(this, button.label, button.done, { width: WIDE, height: TALL });
      this.add.existing(made.setPosition(Math.round((WIDTH - WIDE) / 2), Math.round(HEIGHT / 2)));
    }
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => dropSkins(this));
    this.scene.bringToTop();
  }
}
