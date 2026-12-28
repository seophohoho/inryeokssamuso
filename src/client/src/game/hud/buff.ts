import * as Phaser from "phaser";
import { drinkIcon, effectsOf, type Drink } from "../character/drinks";
import { WIDTH } from "../size";
import { icon, outline, paper, text, type Flow } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ACCENT, PAPER, SIZE, SOFT } from "../ui/theme";
import { clock } from "./overhead";
import { STATUS_AREA } from "./status";

const EDGE = 24;
const TOP = STATUS_AREA.y + STATUS_AREA.tall + 9;
const SIDE = 84;
const SCALE = 2;
const TIME = 30;
const TIP = 330;

export interface Buff {
  drink: Drink;
  left: number;
}

export function explainDrink(flow: Flow, drink: Drink) {
  flow.text(drink.name, { bold: true });
  for (const [what, times] of effectsOf(drink)) {
    flow.row([text(flow.scene, what, { size: SIZE.small, color: SOFT }), text(flow.scene, times, { size: SIZE.small, color: ACCENT })], { gap: 3, space: 6 });
  }
}

export class Buffs {
  private readonly box: Phaser.GameObjects.Container;
  private shown?: Drink;
  private time?: Phaser.GameObjects.Text;
  private tip?: Phaser.GameObjects.Container;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly frame: Phaser.GameObjects.Container,
  ) {
    this.box = new Phaser.GameObjects.Container(scene, WIDTH - EDGE - SIDE, TOP);
    frame.add(this.box);
  }

  get areas() {
    return this.shown ? [{ x: this.box.x, y: this.box.y, wide: SIDE, tall: SIDE + TIME }] : [];
  }

  show(buff: Buff | null) {
    if (buff?.drink !== this.shown) this.draw(buff?.drink);
    if (!buff || !this.time) return;
    const words = clock(buff.left);
    if (this.time.text !== words) this.time.setText(words);
  }

  private draw(drink?: Drink) {
    const { scene, box } = this;
    this.hide();
    box.removeAll(true);
    this.shown = drink;
    this.time = undefined;
    if (!drink) return;
    const skin = new Skin(scene, "slot", SIDE, SIDE).setInteractive({ cursor: "default" });
    const picture = icon(scene, drinkIcon(drink), SCALE);
    this.time = outline(text(scene, "", { size: SIZE.small, bold: true }), PAPER).setOrigin(0.5, 0).setPosition(SIDE / 2, SIDE);
    box.add([skin, picture.setPosition(Math.round((SIDE - picture.displayWidth) / 2), Math.round((SIDE - picture.displayHeight) / 2)), this.time]);
    skin.on("pointerover", () => this.explain(drink));
    skin.on("pointerout", () => this.hide());
  }

  private explain(drink: Drink) {
    this.hide();
    const { box } = paper(this.scene, "tip", TIP, 21, (flow) => {
      explainDrink(flow, drink);
    });
    this.tip = box.setPosition(this.box.x - TIP - 12, this.box.y);
    this.frame.add(box);
  }

  private hide() {
    this.tip?.destroy();
    this.tip = undefined;
  }
}
