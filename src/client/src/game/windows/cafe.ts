import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { closetFile } from "../assets";
import { DRINKS, drinkIcon, type Drink } from "../character/drinks";
import { explainDrink } from "../hud/buff";
import { clock } from "../hud/overhead";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { icon, paper, text, trouble, waiting, type Flow } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { Skin } from "../ui/skin";
import { SHADE, SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { drawTiles } from "./shelf";
import { LEFT, RACK, STAGE, TOP, UNDER } from "./stage";

const TITLE = "카페";
const CALM = "";
const UNSURE = "응답을 받지 못했습니다. 포인트와 남은 시간을 확인해 주세요.";
const KEEPER = { picture: "cafe_cashier", scale: 5, lift: 24 };
const SCENE = UNDER - TOP - 18;
const ASK = { w: 600, button: 192, tall: 60 };

const drinkOf = (key: string | null) => DRINKS.find(({ drink_key }) => drink_key === key)!;

export class Cafe implements App {
  private shell!: WindowScene;
  private purse!: Phaser.GameObjects.Container;
  private label!: Phaser.GameObjects.Container;
  private deal?: Button;
  private picked: Drink | null = null;
  private isShut = false;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.world.events.on("ordered", this.reflect, this);
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.world.events.off("ordered", this.reflect, this);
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
        const keeper = new Phaser.GameObjects.Image(shell, LEFT + STAGE.w / 2, TOP + SCENE - KEEPER.lift, "hall", KEEPER.picture);
        this.purse = new Phaser.GameObjects.Container(shell);
        this.label = new Phaser.GameObjects.Container(shell, LEFT, UNDER);
        this.deal = new Button(shell, "구매하기", () => this.buy(), { look: "main", width: STAGE.w }).setPosition(LEFT, UNDER + 108);
        box.add([new Skin(shell, "stage", STAGE.w, SCENE).setPosition(LEFT, TOP), keeper.setOrigin(0.5, 1).setScale(KEEPER.scale), this.purse, this.label, this.deal]);
        return { x: RACK.x, y: TOP, w: RACK.w, h: MAIN.y + MAIN.h - TOP };
      },
      body: (flow) => this.shelf(flow),
    });
    this.reflect();
  }

  private shelf(flow: Flow) {
    const { shell, world } = this;
    const refresh = drawTiles(flow, {
      shell,
      names: DRINKS.map(({ drink_key }) => drink_key),
      tall: MAIN.y + MAIN.h - TOP,
      chosen: () => this.picked?.drink_key ?? null,
      pick: (key) => {
        this.picked = drinkOf(key);
        refresh();
        this.reflect();
      },
      pictures: (key) => [["ui", drinkIcon(drinkOf(key))]],
      price: (key) => ({ words: String(drinkOf(key).price), owned: false }),
      tip: (words, key) => {
        const drink = drinkOf(key);
        explainDrink(words, drink);
        words.text(`${drink.minutes}분 동안`, { size: SIZE.small, color: SOFT }, 3);
        const short = drink.price - world.points;
        if (short > 0) words.text(`${short}포인트가 모자랍니다.`, { size: SIZE.small, color: SOFT }, 3);
      },
    });
  }

  private reflect() {
    const { shell, world, picked, deal } = this;
    if (!deal) return;
    this.purse.removeAll(true);
    const amount = text(shell, `${world.points}포인트`, { bold: true });
    const right = SHUT - 18;
    this.purse.add([icon(shell, "coin").setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);

    this.label.removeAll(true);
    deal.setOff(world.ordering || !picked || picked.price > world.points);
    const name = text(shell, picked?.name ?? "음료를 골라 보세요", { bold: true, width: STAGE.w });
    this.label.add(name);
    if (!picked) return;
    const y = name.height + 6;
    const short = picked.price - world.points;
    this.label.add([icon(shell, "coin").setPosition(0, y), text(shell, short > 0 ? `${picked.price}포인트 (${short} 모자람)` : `${picked.price}포인트`, { size: SIZE.small }).setPosition(36, y)]);
  }

  private buy() {
    const { picked: drink } = this;
    const now = this.world.drinking;
    if (!drink || this.world.ordering) return;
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
    const ordered = world.drink(drink, replacesUntil);
    this.reflect();
    shell.say("");
    try {
      await ordered;
    } catch (error) {
      const words = error instanceof ApiRequestError && error.status < 500 ? describeError(error).message : UNSURE;
      if (this.isShut) world.events.emit("say", words);
      else shell.say(words);
    }
  }
}
