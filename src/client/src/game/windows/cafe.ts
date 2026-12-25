import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { DRINKS, drinkIcon, effectWords, type Drink } from "../character/drinks";
import { clock } from "../hud/overhead";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { icon, paper, text, trouble, waiting } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { Skin } from "../ui/skin";
import { SHADE, SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { LEFT, RACK, STAGE, TOP } from "./stage";

const TITLE = "카페";
const CALM = "";
const KEEPER = { picture: "cafe_cashier", scale: 6, floor: 24 };
const COLUMNS = 2;
const GAP = 12;
const PAD = 12;
const TALL = MAIN.y + MAIN.h - TOP;
const TAIL = 12;
const BUY = 48;
const ASK = { w: 600, button: 192, tall: 60 };

export class Cafe implements App {
  private shell!: WindowScene;
  private purse!: Phaser.GameObjects.Container;
  private isBusy = false;
  private isShut = false;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    void this.load();
  }

  shut() {
    this.isShut = true;
  }

  private async load() {
    this.shell.show({ title: TITLE, calm: CALM, body: waiting });
    try {
      await this.world.load(closetFile(this.shell));
    } catch (error) {
      if (!this.isShut) this.shell.show({ title: TITLE, calm: CALM, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
      return;
    }
    if (!this.isShut) this.draw();
  }

  private draw(at = 0) {
    const { shell } = this;
    shell.show(
      {
        title: TITLE,
        calm: CALM,
        fixed: (box) => {
          const keeper = new Phaser.GameObjects.Image(shell, LEFT + STAGE.w / 2, TOP + TALL - KEEPER.floor, "hall", KEEPER.picture);
          this.purse = new Phaser.GameObjects.Container(shell);
          box.add([new Skin(shell, "stage", STAGE.w, TALL).setPosition(LEFT, TOP), keeper.setOrigin(0.5, 1).setScale(KEEPER.scale), this.purse]);
          return { x: RACK.x, y: TOP, w: RACK.w, h: TALL };
        },
        body: (flow) => {
          const wide = Math.floor((flow.width - GAP * (COLUMNS - 1)) / COLUMNS);
          for (let i = 0; i < DRINKS.length; i += COLUMNS) {
            const drinks = DRINKS.slice(i, i + COLUMNS);
            const lines = Math.max(...drinks.map((drink) => effectWords(drink).length));
            const row = drinks.map((drink) => this.card(drink, wide, lines));
            row.forEach((card, k) => card.setPosition(flow.x + k * (wide + GAP), flow.y));
            flow.box.add(row);
            flow.y += Math.max(...row.map(({ height }) => height)) + GAP;
          }
          flow.y -= GAP + TAIL;
        },
      },
      at,
    );
    this.count();
  }

  private card(drink: Drink, wide: number, lines: number) {
    const { shell, world } = this;
    const short = drink.price - world.points;
    const [first, ...rest] = effectWords(drink);
    const effects = [`${drink.minutes}분 동안 ${first}`, ...rest];
    return paper(shell, "card", wide, PAD, (flow) => {
      flow.middle(icon(shell, drinkIcon(drink)));
      flow.text(drink.name, { align: "center", bold: true }, 3);
      for (let i = 0; i < lines; i++) flow.text(effects[i] ?? "", { align: "center", size: SIZE.small, color: SOFT });
      flow.put(new Button(shell, "구매하기", () => this.choose(drink), { look: "main", width: flow.width, height: BUY, off: this.isBusy || short > 0 }), 9);
      flow.text(short > 0 ? `${drink.price}포인트 (${short} 모자람)` : `${drink.price}포인트`, { align: "center", size: SIZE.small, color: SOFT }, 3);
      flow.y -= 3;
    }).box;
  }

  private count() {
    const { shell, world } = this;
    const amount = text(shell, `${world.points}포인트`, { bold: true });
    const right = SHUT - 18;
    this.purse.add([icon(shell, "coin").setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);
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
    let failure = "";
    try {
      await world.drink(drink, replacesUntil);
    } catch (error) {
      failure = describeError(error).message;
      await world.load(closetFile(shell)).catch(() => {});
    }
    this.isBusy = false;
    if (!this.isShut) this.draw(shell.at);
    if (!failure) return;
    if (this.isShut) world.events.emit("say", failure);
    else shell.say(failure);
  }
}
