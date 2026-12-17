import * as Phaser from "phaser";
import type { ChatLine } from "../data/sample";
import { saying } from "./saying";

const MOST = 8;
const GAP = 4;
const HOLD = 7000;
const FADE = 1800;
const RISE = 140;

export class Feed {
  private readonly box: Phaser.GameObjects.Container;
  private lines: Phaser.GameObjects.Container[] = [];

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
    x: number,
    y: number,
    private readonly width: number,
  ) {
    this.box = new Phaser.GameObjects.Container(scene, x, y);
    frame.add(this.box);
  }

  setShown(shown: boolean) {
    const { box, scene } = this;
    scene.tweens.killTweensOf(box);
    box.setVisible(shown);
    if (shown) scene.tweens.add({ targets: box, alpha: { from: 0, to: 1 }, duration: RISE });
  }

  clear() {
    for (const line of this.lines) this.drop(line);
    this.lines = [];
  }

  put(words: ChatLine, wait = 0) {
    const { scene } = this;
    const line = saying(scene, words, this.width, true).setAlpha(0);
    this.box.add(line);
    this.lines.push(line);
    while (this.lines.length > MOST) this.drop(this.lines.shift()!);
    let y = 0;
    for (const each of [...this.lines].reverse()) {
      y -= each.height + GAP;
      if (each === line) each.setY(y);
      else scene.tweens.add({ targets: each, y, duration: RISE, ease: "Cubic.easeOut" });
    }
    const gone = () => {
      this.lines = this.lines.filter((each) => each !== line);
      this.drop(line);
    };
    scene.tweens.add({ targets: line, alpha: { from: 0, to: 1 }, duration: RISE });
    scene.tweens.add({ targets: line, alpha: { from: 1, to: 0 }, delay: HOLD + wait, duration: FADE, onComplete: gone });
  }

  private drop(line: Phaser.GameObjects.Container) {
    this.scene.tweens.killTweensOf(line);
    line.destroy();
  }
}
