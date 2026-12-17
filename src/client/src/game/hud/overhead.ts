import * as Phaser from "phaser";
import { icon, outline, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { CREAM, SIZE, ceil3 } from "../ui/theme";
import type { Spot } from "../world/room";

const GAP = 6;
const SPACE = 3;
const TAG = 33;
const WIDE = 300;
const LINES = 4;
const FADE = 250;

export const bubbleTime = (words: string) => Phaser.Math.Clamp(2000 + words.length * 80, 3000, 10000);

export function clock(ms: number) {
  const all = Math.max(0, Math.floor(ms / 1000));
  const two = (value: number) => String(value).padStart(2, "0");
  const hours = Math.floor(all / 3600);
  return `${hours ? `${hours}:` : ""}${two(Math.floor(all / 60) % 60)}:${two(all % 60)}`;
}

function short(made: Phaser.GameObjects.Text) {
  const lines = made.getWrappedText();
  if (lines.length > LINES) made.setText([...lines.slice(0, LINES - 1), lines[LINES - 1].slice(0, -1).trimEnd() + "…"].join("\n"));
  return made;
}

export class Overhead {
  private readonly box: Phaser.GameObjects.Container;
  private readonly timer: Phaser.GameObjects.Container;
  private readonly time: Phaser.GameObjects.Text;
  private bubble: Phaser.GameObjects.Container | null = null;

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
    name: string,
    private readonly since: () => number | null,
  ) {
    this.time = this.label("00:00");
    this.timer = this.tag([icon(scene, "clock", 2), this.time]).setY(-TAG * 2 - GAP).setVisible(false);
    this.box = new Phaser.GameObjects.Container(scene, 0, 0, [this.tag([this.label(name)]).setY(-TAG), this.timer]);
    frame.add(this.box);
  }

  follow({ x, y }: Spot) {
    this.box.setPosition(Math.round(x), Math.round(y));
    const since = this.since();
    this.timer.setVisible(since !== null);
    if (since !== null) {
      const words = clock(Date.now() - since);
      if (words !== this.time.text) {
        this.time.setText(words);
        this.lay(this.timer);
      }
    }
    this.bubble?.setY(this.top());
  }

  say(words: string) {
    const { scene } = this;
    this.bubble?.destroy();
    const said = short(text(scene, words, { size: SIZE.small, width: WIDE, spacing: 3 }));
    const line = Math.max(...said.getWrappedText().map((each) => said.context.measureText(each).width));
    const wide = ceil3(Math.max(48, line + 27));
    const tall = ceil3(said.height + 12);
    const left = -Math.round(wide / 2);
    const tail = icon(scene, "bubble_tail");
    const bubble = new Phaser.GameObjects.Container(scene, 0, this.top(), [
      new Skin(scene, "bubble", wide, tall).setPosition(left, -tall),
      tail.setPosition(-Math.round(tail.displayWidth / 2), -3),
      said.setPosition(left + Math.round((wide - line) / 2), -tall + 6),
    ]);
    this.box.add(bubble);
    this.bubble = bubble;
    const gone = () => {
      bubble.destroy();
      if (this.bubble === bubble) this.bubble = null;
    };
    scene.tweens.add({ targets: bubble, alpha: 0, delay: bubbleTime(words), duration: FADE, onComplete: gone });
  }

  private top() {
    return -(this.timer.visible ? TAG * 2 + GAP : TAG) - GAP - 9;
  }

  private label(words: string) {
    return outline(text(this.scene, words, { size: SIZE.small, color: CREAM }));
  }

  private tag(parts: (Phaser.GameObjects.Image | Phaser.GameObjects.Text)[]) {
    const box = new Phaser.GameObjects.Container(this.scene, 0, 0, parts);
    this.lay(box);
    return box;
  }

  private lay(box: Phaser.GameObjects.Container) {
    const parts = box.list as Phaser.GameObjects.Image[];
    const wide = parts.reduce((sum, part) => sum + part.displayWidth + SPACE, -SPACE);
    let x = -Math.round(wide / 2);
    for (const part of parts) {
      part.setPosition(x, Math.round((TAG - part.displayHeight) / 2));
      x += part.displayWidth + SPACE;
    }
  }
}
