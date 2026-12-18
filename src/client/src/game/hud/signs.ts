import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { text } from "../ui/flow";
import { Keycap } from "../ui/keycap";
import { Skin } from "../ui/skin";
import { ceil3, SIZE } from "../ui/theme";
import type { Spot } from "../world/room";

export interface Sign {
  title: string;
  at: Spot;
  keyed: boolean;
}

interface Slot {
  made: string;
  tag: Phaser.GameObjects.Container;
}

interface Rect {
  x: number;
  y: number;
  wide: number;
  tall: number;
}

const PLAIN = 39;
const KEYED = 48;
const LIFT = 9;
const GAP = 3;
const EDGE = 12;

const overlaps = (a: Rect, b: Rect) => a.x < b.x + b.wide + GAP && b.x < a.x + a.wide + GAP && a.y < b.y + b.tall + GAP && b.y < a.y + a.tall + GAP;

export class Signs {
  private readonly box: Phaser.GameObjects.Container;
  private readonly slots: Slot[] = [];

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
  ) {
    this.box = new Phaser.GameObjects.Container(scene);
    frame.add(this.box);
  }

  show(signs: Sign[], letter: string) {
    while (this.slots.length < signs.length) {
      const tag = new Phaser.GameObjects.Container(this.scene);
      this.box.add(tag);
      this.slots.push({ made: "", tag });
    }
    this.slots.forEach(({ tag }, i) => tag.setVisible(i < signs.length));
    const placed: Rect[] = [];
    const order = signs.map((sign, i) => ({ sign, slot: this.slots[i] })).sort((a, b) => b.sign.at.y - a.sign.at.y);
    for (const { sign, slot } of order) {
      const made = sign.keyed ? `${letter}\n${sign.title}` : sign.title;
      if (made !== slot.made) {
        slot.made = made;
        this.draw(slot.tag, sign.title, sign.keyed ? letter : null);
      }
      const { width: wide, height: tall } = slot.tag;
      const rect = { x: Math.round(sign.at.x - wide / 2), y: Math.round(sign.at.y - tall - LIFT), wide, tall };
      if (sign.keyed) {
        rect.x = Phaser.Math.Clamp(rect.x, EDGE, WIDTH - wide - EDGE);
        rect.y = Phaser.Math.Clamp(rect.y, EDGE, HEIGHT - tall - EDGE);
      }
      const blocker = () => placed.find((other) => overlaps(rect, other));
      for (let hit = blocker(); hit; hit = blocker()) rect.y = hit.y - tall - GAP;
      placed.push(rect);
      slot.tag.setPosition(rect.x, rect.y);
    }
  }

  private draw(tag: Phaser.GameObjects.Container, title: string, letter: string | null) {
    const { scene } = this;
    const tall = letter === null ? PLAIN : KEYED;
    const key = letter === null ? null : new Keycap(scene, letter);
    const name = text(scene, title, { size: SIZE.small });
    name.setPosition(key ? key.width + 21 : 15, Math.round((tall - name.height) / 2));
    key?.setPosition(9, Math.round((tall - key.height) / 2));
    const wide = ceil3(name.x + name.width + 15);
    tag.removeAll(true);
    tag.add([new Skin(scene, "tip", wide, tall), ...(key ? [key] : []), name]).setSize(wide, tall);
  }
}
