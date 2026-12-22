import * as Phaser from "phaser";
import type { Spot } from "@shared/logic/room";
import { HEIGHT, PX, WIDTH } from "../size";
import { text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ceil3, SIZE, SOFT } from "../ui/theme";
import { Arrow } from "./arrow";
import { GAP, overlaps, type Rect } from "./signs";

export interface Beacon {
  title: string;
  target: Rect;
}

interface Slot {
  tag: Phaser.GameObjects.Container;
  skin: Skin;
  arrow: Arrow;
  at: Spot;
}

const EDGE = 24;
const TALL = 63;
const PAD = 15;
const ARROW = 39;
const SPACE = 12;
const EASE = 90;
const BOB = [0, PX, PX * 2, PX];
const STEP = 180;
const MIDDLE = { x: WIDTH / 2, y: HEIGHT / 2 };

const centerOf = ({ x, y, wide, tall }: Rect): Spot => ({ x: x + wide / 2, y: y + tall / 2 });

const isHidden = ({ x, y }: Spot) => x < 0 || x > WIDTH || y < 0 || y > HEIGHT;

function atEdge(target: Rect, wide: number, tall: number): Rect {
  const to = centerOf(target);
  const x = to.x - MIDDLE.x;
  const y = to.y - MIDDLE.y;
  const part = Math.min((MIDDLE.x - EDGE - wide / 2) / Math.abs(x), (MIDDLE.y - EDGE - tall / 2) / Math.abs(y));
  return { x: Math.round(MIDDLE.x + x * part - wide / 2), y: Math.round(MIDDLE.y + y * part - tall / 2), wide, tall };
}

export class Beacons {
  private readonly box: Phaser.GameObjects.Container;
  private readonly slots = new Map<string, Slot>();

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
  ) {
    this.box = new Phaser.GameObjects.Container(scene);
    frame.add(this.box);
  }

  show(beacons: Beacon[], taken: Rect[], dragging: boolean) {
    for (const { skin } of this.slots.values()) skin.input!.enabled = !dragging;
    const hidden = beacons.filter(({ target }) => isHidden(centerOf(target)));
    const titles = new Set(hidden.map(({ title }) => title));
    for (const [title, { tag }] of this.slots) if (!titles.has(title)) tag.setVisible(false);
    const fromMiddle = (rect: Rect) => Math.abs(centerOf(rect).y - MIDDLE.y);
    const placed = [...taken];
    const order = hidden
      .map(({ title, target }) => {
        const slot = this.slotOf(title);
        return { slot, target, rect: atEdge(target, slot.tag.width, slot.tag.height) };
      })
      .sort((a, b) => fromMiddle(b.rect) - fromMiddle(a.rect));
    for (const { slot, target, rect } of order) {
      const isLow = centerOf(rect).y > MIDDLE.y;
      const blocker = () => placed.find((other) => overlaps(rect, other));
      for (let hit = blocker(); hit; hit = blocker()) rect.y = isLow ? hit.y - rect.tall - GAP : hit.y + hit.tall + GAP;
      placed.push(rect);
      this.move(slot, rect);
      this.point(slot, centerOf(target));
    }
  }

  private move(slot: Slot, { x, y }: Rect) {
    const { tag, at } = slot;
    const left = tag.visible ? Math.exp(-this.scene.game.loop.delta / EASE) : 0;
    slot.at = { x: x + (at.x - x) * left, y: y + (at.y - y) * left };
    tag.setPosition(Math.round(slot.at.x), Math.round(slot.at.y)).setVisible(true);
  }

  private point({ tag, arrow }: Slot, to: Spot) {
    const top = (TALL - ARROW) / 2;
    const angle = Math.atan2(to.y - tag.y - TALL / 2, to.x - tag.x - PAD - ARROW / 2);
    const bob = BOB[Math.floor(this.scene.time.now / STEP) % BOB.length];
    const [x, y] = arrow.aim(angle).way;
    arrow.setPosition(PAD + x * bob, top + y * bob);
  }

  private slotOf(title: string) {
    const made = this.slots.get(title);
    if (made) return made;
    const { scene } = this;
    const name = text(scene, title, { size: SIZE.small });
    const note = text(scene, "이쪽에 있어요!", { size: SIZE.small, color: SOFT });
    const x = PAD + ARROW + SPACE;
    const wide = ceil3(x + Math.max(name.width, note.width) + PAD);
    const top = Math.round((TALL - name.height - note.height) / 2);
    const arrow = new Arrow(scene);
    const skin = new Skin(scene, "tip", wide, TALL).setInteractive({ cursor: "default" });
    const tag = new Phaser.GameObjects.Container(scene, 0, 0, [skin, arrow, name.setPosition(x, top), note.setPosition(x, top + name.height)]);
    tag.setSize(wide, TALL).setVisible(false);
    this.box.add(tag);
    const slot = { tag, skin, arrow, at: { x: 0, y: 0 } };
    this.slots.set(title, slot);
    return slot;
  }
}
