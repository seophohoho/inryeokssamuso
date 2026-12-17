import type * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { priceOf } from "../character/catalog";
import { fitting, SLOTS, SLOT_TITLES, type ClosetFile, type Slot } from "../character/closet";
import type { Look } from "../character/look";
import { wearName } from "../character/names";
import { Button } from "../ui/button";
import { icon, text, trouble, waiting } from "../ui/flow";
import { SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, PAD, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { drawShelf, dyeShelf } from "./shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER } from "./stage";

const TITLE = "상점";
const CALM = "공부 모드를 1분 하면 1포인트를 얻습니다.";

export class Shop implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private slot: Slot = "top";
  private picked: string | null = null;
  private isShut = false;
  private isBusy = false;
  private purse!: Phaser.GameObjects.Container;
  private label!: Phaser.GameObjects.Container;
  private deal!: Button;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.closet = closetFile(shell);
    const before = this.world.look;
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look]);
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.stage.shut();
  }

  private get trying(): Look {
    const { look } = this.world;
    return this.picked ? { ...look, [this.slot]: this.picked } : look;
  }

  private async load() {
    this.shell.show({ title: TITLE, calm: CALM, body: waiting });
    try {
      await this.world.load(this.closet);
    } catch (error) {
      if (!this.isShut) this.shell.show({ title: TITLE, calm: CALM, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
      return;
    }
    if (this.isShut) return;
    dyeShelf(this.shell, this.world.look.hair_color);
    this.draw();
  }

  private draw(at = 0) {
    const { shell, world, slot } = this;
    const goods = fitting(this.closet, slot, world.look.body).filter(({ name }) => priceOf(slot, name) > 0);
    let refresh = () => {};
    this.shell.show(
      {
        title: TITLE,
        calm: CALM,
        tabs: {
          items: SLOTS.filter((each) => each !== "body").map((each) => ({ key: each, title: SLOT_TITLES[each], icon: "tab_" + each })),
          at: slot,
          pick: (each) => {
            this.slot = each as Slot;
            this.picked = null;
            this.draw();
          },
        },
        fixed: (box) => {
          this.stage.draw(box);
          this.purse = shell.make.container({}, false);
          this.label = shell.make.container({}, false).setPosition(LEFT, UNDER);
          this.deal = new Button(shell, "사기", () => void this.trade(), { look: "main", width: STAGE.w }).setPosition(LEFT, UNDER + 108);
          box.add([this.purse, this.label, this.deal]);
          return { x: RACK.x, y: TOP, w: RACK.w, h: MAIN.y + MAIN.h - TOP };
        },
        body: (flow) => {
          refresh = drawShelf(flow, {
            shell,
            slot,
            body: world.look.body,
            names: goods.map(({ name }) => name),
            tall: MAIN.y + MAIN.h - TOP,
            chosen: () => this.picked,
            pick: (name) => {
              this.picked = name;
              refresh();
              this.reflect();
            },
            price: (name) => (world.owns(slot, name) ? { words: "가짐", owned: true } : { words: String(priceOf(slot, name)), owned: false }),
            tip: (words, name) => {
              words.text(wearName(slot, name!), { bold: true });
              const short = priceOf(slot, name!) - world.points;
              const state = world.owns(slot, name!) ? "이미 가진 상품입니다." : short > 0 ? `${short}포인트가 모자랍니다.` : "살 수 있습니다.";
              words.text(state, { size: SIZE.small, color: SOFT }, 3);
            },
          });
        },
      },
      at,
    );
    this.reflect();
  }

  private reflect() {
    const { shell, world, slot, picked } = this;
    this.purse.removeAll(true);
    const amount = text(shell, `${world.points}포인트`, { size: SIZE.body, bold: true });
    const coin = icon(shell, "coin");
    const right = MAIN.x + MAIN.w - PAD;
    this.purse.add([coin.setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);

    this.label.removeAll(true);
    const name = text(shell, picked ? wearName(slot, picked) : "옷을 골라 보세요", { size: SIZE.body, bold: true, width: STAGE.w });
    this.label.add(name);
    if (picked) {
      const price = priceOf(slot, picked);
      const owned = world.owns(slot, picked);
      const short = price - world.points;
      const words = owned ? "이미 가진 상품입니다." : short > 0 ? `${price}포인트 (${short} 모자람)` : `${price}포인트`;
      const y = name.height + 6;
      this.label.add([icon(shell, owned ? "tick" : "coin").setPosition(0, y), text(shell, words, { size: SIZE.small }).setPosition(36, y)]);
      this.deal.setWords(owned ? "입기" : "사기").setOff(this.isBusy || (owned ? world.look[slot] === picked : short > 0));
    } else {
      this.deal.setWords("사기").setOff(true);
    }
    void this.stage.show(this.trying);
  }

  private async trade() {
    const { world, slot, picked, shell } = this;
    if (!picked || this.isBusy) return;
    const owned = world.owns(slot, picked);
    this.isBusy = true;
    this.reflect();
    let words = owned ? "갈아입었습니다." : "샀습니다. 바로 입거나 옷장에서 입을 수 있습니다.";
    try {
      await (owned ? world.wear({ ...world.look, [slot]: picked }) : world.buy(slot, picked));
    } catch (error) {
      words = describeError(error).message;
    }
    this.isBusy = false;
    if (this.isShut) return;
    this.draw(shell.at);
    shell.say(words);
  }
}
