import * as Phaser from "phaser";
import { WIDTH } from "../size";
import { icon, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ceil3, CREAM, SIZE, SOFT } from "../ui/theme";

const EDGE = 24;
const HEAD = 42;
const TOP = 45;
const ROW = 45;
const PAD = 15;
const SPACE = 9;
const LEAST = 204;

export class Status {
  private readonly box: Phaser.GameObjects.Container;
  private shown = "";

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
  ) {
    this.box = new Phaser.GameObjects.Container(scene);
    frame.add(this.box);
  }

  get area() {
    const { x, y, width, height } = this.box;
    return { x, y, wide: width, tall: height };
  }

  show(place: string, points: number) {
    const key = `${place}\n${points}`;
    if (key === this.shown) return;
    this.shown = key;
    const { scene } = this;
    const middle = (part: { displayHeight: number }, top: number, tall: number) => top + Math.round((tall - part.displayHeight) / 2);
    const pin = icon(scene, "pin");
    const name = text(scene, place, { bold: true, color: CREAM });
    const coin = icon(scene, "coin");
    const amount = text(scene, points.toLocaleString("ko-KR"), { bold: true });
    const unit = text(scene, "P", { size: SIZE.small, color: SOFT });
    const head = pin.displayWidth + SPACE + name.width;
    const row = coin.displayWidth + SPACE * 2 + amount.width + 6 + unit.width;
    const wide = ceil3(Math.max(LEAST, PAD * 2 + head, PAD * 2 + row));
    const right = wide - PAD;
    this.box.removeAll(true);
    this.box.add([
      new Skin(scene, "plate", wide, TOP + ROW).setInteractive({ cursor: "default" }),
      pin.setPosition(PAD, middle(pin, 0, HEAD)),
      name.setPosition(PAD + pin.displayWidth + SPACE, middle(name, 0, HEAD)),
      coin.setPosition(PAD, middle(coin, TOP, ROW - 6)),
      unit.setPosition(right - unit.width, middle(unit, TOP, ROW - 6) + 1),
      amount.setPosition(right - unit.width - 6 - amount.width, middle(amount, TOP, ROW - 6)),
    ]);
    this.box.setPosition(WIDTH - EDGE - wide, EDGE).setSize(wide, TOP + ROW);
  }
}
