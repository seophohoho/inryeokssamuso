import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { text } from "../ui/flow";
import { Keycap } from "../ui/keycap";
import { Skin } from "../ui/skin";
import { ceil3, SIZE, SOFT } from "../ui/theme";
import type { Spot } from "@shared/logic/room";

export interface Sign {
  title: string;
  at: Spot;
  under: Spot | null;
  keyed: boolean;
  click: boolean;
}

interface Slot {
  made: string;
  tag: Phaser.GameObjects.Container;
}

export interface Rect {
  x: number;
  y: number;
  wide: number;
  tall: number;
}

const PLAIN = 39;
const ROW = 27;
const SPACE = 6;
const LIFT = 9;
export const GAP = 3;
const EDGE = 12;
const BAR = 102;

export const overlaps = (a: Rect, b: Rect) => a.x < b.x + b.wide + GAP && b.x < a.x + a.wide + GAP && a.y < b.y + b.tall + GAP && b.y < a.y + a.tall + GAP;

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

  show(signs: Sign[], letter: string, taken: Rect[]) {
    while (this.slots.length < signs.length) {
      const tag = new Phaser.GameObjects.Container(this.scene);
      this.box.add(tag);
      this.slots.push({ made: "", tag });
    }
    this.slots.forEach(({ tag }, i) => tag.setVisible(i < signs.length));
    const placed: Rect[] = [];
    const order = signs.map((sign, i) => ({ sign, slot: this.slots[i] })).sort((a, b) => b.sign.at.y - a.sign.at.y);
    for (const { sign, slot } of order) {
      const made = sign.keyed ? `${letter}\n${sign.click}\n${sign.title}` : sign.title;
      if (made !== slot.made) {
        slot.made = made;
        this.draw(slot.tag, sign.title, sign.keyed ? letter : null, sign.click);
      }
      const { width: wide, height: tall } = slot.tag;
      const y = sign.under ? Math.min(sign.under.y + LIFT, HEIGHT - BAR - tall) : sign.at.y - tall - LIFT;
      const rect = { x: Math.round(sign.at.x - wide / 2), y: Math.round(y), wide, tall };
      if (sign.keyed) {
        rect.x = Phaser.Math.Clamp(rect.x, EDGE, WIDTH - wide - EDGE);
        rect.y = Phaser.Math.Clamp(rect.y, EDGE, HEIGHT - tall - EDGE);
      }
      const blocker = () => [...taken, ...placed].find((other) => overlaps(rect, other));
      for (let hit = blocker(); hit; hit = blocker()) rect.y = hit.y - tall - GAP;
      placed.push(rect);
      slot.tag.setPosition(rect.x, rect.y);
    }
    return placed;
  }

  private draw(tag: Phaser.GameObjects.Container, title: string, letter: string | null, click: boolean) {
    const { scene } = this;
    const quiet = { size: SIZE.small, color: SOFT };
    const name = text(scene, title, { size: SIZE.small });
    const parts = letter === null ? [] : [text(scene, "가까이서", quiet), new Keycap(scene, letter, { tall: ROW, pad: 6 }), ...(click ? [text(scene, "또는 클릭", quiet)] : [])];
    const long = parts.reduce((sum, part) => sum + part.width + SPACE, -SPACE);
    const wide = ceil3(Math.max(name.width, long) + 30);
    const tall = parts.length ? PLAIN + ROW + SPACE : PLAIN;
    name.setPosition(Math.round((wide - name.width) / 2), Math.round((PLAIN - name.height) / 2));
    let x = Math.round((wide - long) / 2);
    for (const part of parts) {
      part.setPosition(x, PLAIN - 3 + Math.round((ROW - part.height) / 2));
      x += part.width + SPACE;
    }
    tag.removeAll(true);
    tag.add([new Skin(scene, "tip", wide, tall), name, ...parts]).setSize(wide, tall);
  }
}
