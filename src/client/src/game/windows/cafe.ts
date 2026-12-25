import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { DRINKS, drinkIcon, effectWords, type Drink } from "../character/drinks";
import { clock } from "../hud/overhead";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { Flow, icon, paper, text, trouble, waiting } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { Skin } from "../ui/skin";
import { ACCENT, SHADE, SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { LEFT, RACK, STAGE, TOP } from "./stage";

const TITLE = "카페";
const CALM = "음료는 사는 즉시 마십니다. 한 번에 한 종류만 되고, 같은 음료를 또 사면 시간이 이어집니다.";
const KEEPER = { picture: "cafe_cashier", scale: 4, floor: 24 };
const COLUMNS = 2;
const GAP = 12;
const PAD = 21;
const PICTURE = { w: 72, h: 96, space: 15 };
const TICK = 500;
const ASK = { w: 600, button: 192, tall: 60 };
const LINES = Math.max(...DRINKS.map((drink) => effectWords(drink).length));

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
      flow.box.add(icon(shell, drinkIcon(drink)).setPosition(flow.x, top));
      const words = new Flow(shell, flow.box, flow.x + PICTURE.w + PICTURE.space, top + 3, flow.width - PICTURE.w - PICTURE.space);
      words.text(drink.name, { bold: true });
      const effects = effectWords(drink);
      effects.forEach((line, i) => words.text(line, { size: SIZE.small, color: SOFT }, i ? 3 : 6));
      const last = words.y;
      words.text(short > 0 ? `${short}포인트 모자람` : `${drink.minutes}분 동안`, { size: SIZE.small, color: SOFT }, 3);
      flow.y = Math.max(top + PICTURE.h, words.y + (words.y - last) * (LINES - effects.length));
      flow.put(new Button(shell, `${drink.price}포인트`, () => this.choose(drink), { look: "main", icon: "coin", width: flow.width, off: this.isBusy || short > 0 }), 15);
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
    const now = world.drinking;
    if (!now) return void board.add(text(shell, "마신 음료가 없습니다.", { size: SIZE.small, color: SOFT }));
    const time = text(shell, clock(now.left), { bold: true, color: ACCENT });
    board.add([text(shell, now.drink.name, { size: SIZE.small, color: SOFT }), time.setPosition(STAGE.w - time.width, -3)]);
  }

  private choose(drink: Drink) {
    const now = this.world.drinking;
    if (this.isBusy) return;
    if (!now || now.drink === drink) return void this.order(drink, null);
    openPopup(this.shell, (popup) => {
      const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0);
      const { box, skin } = paper(popup, "panel", ASK.w, 42, (flow) => {
        flow.text(`${drink.name}로 바꿔 마시겠습니까?`, { align: "center", bold: true });
        flow.text(`${now.drink.name}의 남은 시간(${clock(now.left)})이 사라집니다.`, { align: "center", size: SIZE.small, color: SOFT }, 12);
        const no = new Button(popup, "아니요", () => popup.close(), { width: ASK.button, height: ASK.tall });
        const yes = new Button(popup, "바꾸기", () => {
          popup.close();
          void this.order(drink, now.until);
        }, { look: "main", width: ASK.button, height: ASK.tall });
        flow.row([yes, no], { align: "center", gap: 30, space: 24 });
      });
      skin.setInteractive({ cursor: "default" });
      popup.frame.add([shade, box.setPosition((WIDTH - box.width) / 2, Math.round((HEIGHT - box.height) / 2))]);
    });
  }

  private async order(drink: Drink, replacesUntil: string | null) {
    const { shell, world } = this;
    this.isBusy = true;
    this.draw(shell.at);
    let words = `${drink.name}: ${drink.minutes}분 동안 ${effectWords(drink).join(", ")}`;
    try {
      await world.drink(drink, replacesUntil);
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
