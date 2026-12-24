import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { DRINKS, EFFECTS, effectWords, type Drink } from "../character/drinks";
import { clock } from "../hud/overhead";
import { Button } from "../ui/button";
import { Flow, icon, paper, text, trouble, waiting } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ACCENT, SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { LEFT, RACK, STAGE, TOP } from "./stage";

const TITLE = "카페";
const CALM = "음료는 사는 즉시 마십니다. 같은 효과를 또 사면 시간이 이어집니다.";
const KEEPER = { picture: "cafe_cashier", scale: 4, floor: 24 };
const COLUMNS = 2;
const GAP = 12;
const PAD = 21;
const PICTURE = { w: 72, h: 96, space: 15 };
const TICK = 500;

export class Cafe implements App {
  private shell!: WindowScene;
  private purse!: Phaser.GameObjects.Container;
  private board!: Phaser.GameObjects.Container;
  private ticking?: Phaser.Time.TimerEvent;
  private isBusy = false;
  private isShut = false;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.ticking?.remove();
  }

  private async load() {
    this.shell.show({ title: TITLE, calm: CALM, body: waiting });
    try {
      await this.world.load(closetFile(this.shell));
    } catch (error) {
      if (!this.isShut) this.shell.show({ title: TITLE, calm: CALM, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
      return;
    }
    if (this.isShut) return;
    this.draw();
    this.ticking = this.shell.time.addEvent({ delay: TICK, loop: true, callback: () => this.tell() });
  }

  private draw(at = 0) {
    const { shell } = this;
    shell.show(
      {
        title: TITLE,
        calm: CALM,
        fixed: (box) => {
          const keeper = new Phaser.GameObjects.Image(shell, LEFT + STAGE.w / 2, TOP + STAGE.h - KEEPER.floor, "hall", KEEPER.picture);
          this.purse = new Phaser.GameObjects.Container(shell);
          this.board = new Phaser.GameObjects.Container(shell, LEFT, TOP + STAGE.h + 18);
          box.add([new Skin(shell, "stage", STAGE.w, STAGE.h).setPosition(LEFT, TOP), keeper.setOrigin(0.5, 1).setScale(KEEPER.scale), this.purse, this.board]);
          return { x: RACK.x, y: TOP, w: RACK.w, h: MAIN.y + MAIN.h - TOP };
        },
        body: (flow) => {
          const wide = Math.floor((flow.width - GAP * (COLUMNS - 1)) / COLUMNS);
          const cards = DRINKS.map((drink) => this.card(drink, wide));
          for (let i = 0; i < cards.length; i += COLUMNS) {
            const row = cards.slice(i, i + COLUMNS);
            row.forEach((card, k) => card.setPosition(flow.x + k * (wide + GAP), flow.y));
            flow.box.add(row);
            flow.y += Math.max(...row.map(({ height }) => height)) + GAP;
          }
          flow.y -= GAP;
        },
      },
      at,
    );
    this.count();
    this.tell();
  }

  private card(drink: Drink, wide: number) {
    const { shell, world } = this;
    const short = drink.price - world.points;
    return paper(shell, "card", wide, PAD, (flow) => {
      const top = flow.y;
      flow.box.add(icon(shell, `drink_${drink.drink_key}`).setPosition(flow.x, top));
      const words = new Flow(shell, flow.box, flow.x + PICTURE.w + PICTURE.space, top + 3, flow.width - PICTURE.w - PICTURE.space);
      words.text(drink.name, { bold: true });
      effectWords(drink).forEach((line, i) => words.text(line, { size: SIZE.small, color: SOFT }, i ? 3 : 6));
      words.text(short > 0 ? `${short}포인트 모자람` : `${drink.minutes}분 동안`, { size: SIZE.small, color: SOFT }, 3);
      flow.y = Math.max(top + PICTURE.h, words.y);
      flow.put(new Button(shell, `${drink.price}포인트`, () => void this.order(drink), { look: "main", icon: "coin", width: flow.width, off: this.isBusy || short > 0 }), 15);
    }).box;
  }

  private count() {
    const { shell, world } = this;
    const amount = text(shell, `${world.points}포인트`, { bold: true });
    const right = SHUT - 18;
    this.purse.add([icon(shell, "coin").setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);
  }

  private tell() {
    const { shell, world, board } = this;
    board.removeAll(true);
    let y = 0;
    for (const { effect, left } of world.effects) {
      const title = text(shell, EFFECTS[effect].title, { size: SIZE.small, color: SOFT }).setPosition(0, y);
      const time = text(shell, clock(left), { bold: true, color: ACCENT });
      board.add([title, time.setPosition(STAGE.w - time.width, y - 3)]);
      y += 36;
    }
    if (!y) board.add(text(shell, "마신 음료가 없습니다.", { size: SIZE.small, color: SOFT }));
  }

  private async order(drink: Drink) {
    if (this.isBusy) return;
    const { shell, world } = this;
    this.isBusy = true;
    this.draw(shell.at);
    let words = `${drink.name}: ${drink.minutes}분 동안 ${effectWords(drink).join(", ")}`;
    try {
      await world.drink(drink);
    } catch (error) {
      words = describeError(error).message;
      await world.load(closetFile(shell)).catch(() => {});
    }
    this.isBusy = false;
    if (this.isShut) return void world.events.emit("say", words);
    this.draw(shell.at);
    shell.say(words);
  }
}
