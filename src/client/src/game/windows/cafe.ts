import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { DRINKS, drinkIcon, effectWords, type Drink } from "../character/drinks";
import { clock } from "../hud/overhead";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { icon, paper, text, trouble, waiting, type Flow } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import { SHADE, SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { LEFT, RACK, STAGE, TOP, UNDER } from "./stage";

const TITLE = "카페";
const CALM = "";
const KEEPER = { picture: "cafe_cashier", scale: 5, sink: 36 };
const COLUMNS = 2;
const GAP = 6;
const TAIL = 12;
const TILE = { h: 288, top: 21, scale: 5, name: 189, price: 246 };
const ASK = { w: 600, button: 192, tall: 60 };

const details = (drink: Drink) => [...effectWords(drink), `${drink.minutes}분 동안`];

export class Cafe implements App {
  private shell!: WindowScene;
  private purse!: Phaser.GameObjects.Container;
  private label!: Phaser.GameObjects.Container;
  private deal!: Button;
  private picked: Drink | null = null;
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

  private draw() {
    const { shell } = this;
    shell.show({
      title: TITLE,
      calm: CALM,
      fixed: (box) => {
        const keeper = new Phaser.GameObjects.Image(shell, LEFT + STAGE.w / 2, TOP + STAGE.h + KEEPER.sink, "hall", KEEPER.picture);
        this.purse = new Phaser.GameObjects.Container(shell);
        this.label = new Phaser.GameObjects.Container(shell, LEFT, TOP + STAGE.h + 15);
        this.deal = new Button(shell, "구매하기", () => this.buy(), { look: "main", width: STAGE.w }).setPosition(LEFT, UNDER + 108);
        box.add([new Skin(shell, "stage", STAGE.w, STAGE.h).setPosition(LEFT, TOP), keeper.setOrigin(0.5, 1).setScale(KEEPER.scale), this.purse, this.label, this.deal]);
        return { x: RACK.x, y: TOP, w: RACK.w, h: MAIN.y + MAIN.h - TOP };
      },
      body: (flow) => this.shelf(flow),
    });
    this.reflect();
  }

  private shelf(flow: Flow) {
    const { shell, world } = this;
    const wide = Math.floor((flow.width - GAP * (COLUMNS - 1)) / COLUMNS / 3) * 3;
    const shades = DRINKS.map((drink, i) => {
      const x = flow.x + (i % COLUMNS) * (wide + GAP);
      const y = flow.y + Math.floor(i / COLUMNS) * (TILE.h + GAP);
      const middle = (width: number) => x + Math.round((wide - width) / 2);
      const skin = new Skin(shell, "slot", wide, TILE.h).setPosition(x, y);
      const picture = icon(shell, drinkIcon(drink), TILE.scale);
      const name = text(shell, drink.name, { bold: true });
      const coin = icon(shell, "coin");
      const price = text(shell, String(drink.price), { size: SIZE.small, bold: true });
      const left = middle(coin.displayWidth + 9 + price.width);
      flow.box.add([
        skin,
        picture.setPosition(middle(picture.displayWidth), y + TILE.top),
        name.setPosition(middle(name.width), y + TILE.name),
        coin.setPosition(left, y + TILE.price - Math.round(coin.displayHeight / 2)),
        price.setPosition(left + coin.displayWidth + 9, y + TILE.price - Math.round(price.height / 2)),
      ]);
      const shade = (hovered: boolean) => skin.dress(drink === this.picked ? "slot_on" : hovered ? "slot_hover" : "slot");
      onTap(skin, () => {
        this.picked = drink;
        shades.forEach((dim) => dim(false));
        this.reflect();
      });
      skin.on("pointerover", () => {
        shade(true);
        shell.tip(skin, (words) => {
          words.text(drink.name, { bold: true });
          for (const line of details(drink)) words.text(line, { size: SIZE.small, color: SOFT }, 3);
          const short = drink.price - world.points;
          if (short > 0) words.text(`${short}포인트가 모자랍니다.`, { size: SIZE.small, color: SOFT }, 3);
        });
      });
      skin.on("pointerout", () => {
        shade(false);
        shell.tip(null);
      });
      shade(false);
      return shade;
    });
    flow.y += Math.ceil(DRINKS.length / COLUMNS) * (TILE.h + GAP) - GAP - TAIL;
  }

  private reflect() {
    const { shell, world, picked } = this;
    this.purse.removeAll(true);
    const amount = text(shell, `${world.points}포인트`, { bold: true });
    const right = SHUT - 18;
    this.purse.add([icon(shell, "coin").setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);

    this.label.removeAll(true);
    this.deal.setOff(this.isBusy || !picked || picked.price > world.points);
    const name = text(shell, picked?.name ?? "음료를 골라 보세요", { bold: true, width: STAGE.w });
    this.label.add(name);
    if (!picked) return;
    let y = name.height + 3;
    for (const line of details(picked)) {
      const words = text(shell, line, { size: SIZE.small, color: SOFT }).setPosition(0, y);
      this.label.add(words);
      y += words.height;
    }
    const short = picked.price - world.points;
    this.label.add([icon(shell, "coin").setPosition(0, y + 3), text(shell, short > 0 ? `${picked.price}포인트 (${short} 모자람)` : `${picked.price}포인트`, { size: SIZE.small }).setPosition(36, y + 3)]);
  }

  private buy() {
    const { picked: drink } = this;
    const now = this.world.drinking;
    if (!drink || this.isBusy) return;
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
    this.reflect();
    shell.say("");
    let failure = "";
    try {
      await world.drink(drink, replacesUntil);
    } catch (error) {
      failure = describeError(error).message;
      await world.load(closetFile(shell)).catch(() => {});
    }
    this.isBusy = false;
    if (!this.isShut) this.reflect();
    if (!failure) return;
    if (this.isShut) world.events.emit("say", failure);
    else shell.say(failure);
  }
}
