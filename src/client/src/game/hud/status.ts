import * as Phaser from "phaser";
import type { DrinkEffect } from "@shared/types/contracts";
import { EFFECTS } from "../character/drinks";
import { WIDTH } from "../size";
import { icon, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ceil3, CREAM, SIZE, SOFT } from "../ui/theme";
import { clock } from "./overhead";

const EDGE = 24;
const HEAD = 42;
const TOP = 45;
const ROW = 45;
const PAD = 15;
const SPACE = 9;
const LEAST = 204;
const LINE = 33;

export class Status {
  private readonly box: Phaser.GameObjects.Container;
  private shown = "";
  private readonly times = new Map<DrinkEffect, Phaser.GameObjects.Text>();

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

  show(place: string, points: number, effects: { effect: DrinkEffect; left: number }[]) {
    const key = [place, points, ...effects.map(({ effect, left }) => effect + clock(left).length)].join("\n");
    if (key !== this.shown) this.draw(place, points, effects);
    this.shown = key;
    for (const { effect, left } of effects) {
      const words = clock(left);
      const time = this.times.get(effect)!;
      if (time.text !== words) time.setText(words);
    }
  }

  private draw(place: string, points: number, effects: { effect: DrinkEffect; left: number }[]) {
    const { scene } = this;
    const middle = (part: { displayHeight: number }, top: number, tall: number) => top + Math.round((tall - part.displayHeight) / 2);
    const pin = icon(scene, "pin");
    const name = text(scene, place, { bold: true, color: CREAM });
    const coin = icon(scene, "coin");
    const amount = text(scene, points.toLocaleString("ko-KR"), { bold: true });
    const unit = text(scene, "P", { size: SIZE.small, color: SOFT });
    const head = pin.displayWidth + SPACE + name.width;
    const row = coin.displayWidth + SPACE * 2 + amount.width + 6 + unit.width;
    const lines = effects.map(({ effect, left }) => ({ effect, title: text(scene, EFFECTS[effect].title, { size: SIZE.small, color: SOFT }), time: text(scene, clock(left), { size: SIZE.small, bold: true }) }));
    const wide = ceil3(Math.max(LEAST, PAD * 2 + head, PAD * 2 + row, ...lines.map(({ title, time }) => PAD * 2 + title.width + SPACE * 2 + time.width)));
    const tall = TOP + ROW + lines.length * LINE;
    const right = wide - PAD;
    this.box.removeAll(true);
    this.box.add([
      new Skin(scene, "plate", wide, tall).setInteractive({ cursor: "default" }),
      pin.setPosition(PAD, middle(pin, 0, HEAD)),
      name.setPosition(PAD + pin.displayWidth + SPACE, middle(name, 0, HEAD)),
      coin.setPosition(PAD, middle(coin, TOP, ROW - 6)),
      unit.setPosition(right - unit.width, middle(unit, TOP, ROW - 6) + 1),
      amount.setPosition(right - unit.width - 6 - amount.width, middle(amount, TOP, ROW - 6)),
    ]);
    this.times.clear();
    lines.forEach(({ effect, title, time }, i) => {
      const y = TOP + ROW - 6 + i * LINE;
      this.box.add([title.setPosition(PAD, middle(title, y, LINE)), time.setOrigin(1, 0).setPosition(right, middle(time, y, LINE))]);
      this.times.set(effect, time);
    });
    this.box.setPosition(WIDTH - EDGE - wide, EDGE).setSize(wide, tall);
  }
}
