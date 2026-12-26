import type * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { priceOf } from "../character/catalog";
import { fitting, GOODS, SLOT_TITLES, type ClosetFile, type Goods } from "../character/closet";
import { putOn, wornIn, type Look } from "../character/look";
import { wearName } from "../character/names";
import { Button } from "../ui/button";
import { icon, text, trouble, waiting } from "../ui/flow";
import { SIZE, SOFT } from "../ui/theme";
import { LINE, MAIN, SHUT, type App, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { drawShelf, dyeShelf } from "./shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER, type Showing } from "./stage";

const TITLE = "상점";
const CALM = "공부 모드를 1분 하면 1포인트를 얻습니다.";
const WORDS = {
  wear: { ask: "옷을 골라 보세요", use: "입기", used: "갈아입었습니다.", bought: "샀습니다. 바로 입거나 옷장에서 입을 수 있습니다." },
  gear: { ask: "노트북을 골라 보세요", use: "쓰기", used: "노트북을 바꿨습니다.", bought: "샀습니다. 바로 쓰거나 옷장에서 바꿀 수 있습니다." },
  ride: { ask: "탈것을 골라 보세요", use: "타기", used: "탈것에 탔습니다. 걸을 때와 같은 키로 움직입니다.", bought: "샀습니다. 바로 타거나 옷장에서 탈 수 있습니다." },
  pet: { ask: "펫을 골라 보세요", use: "데려가기", used: "펫을 데려왔습니다. 뒤를 따라다닙니다.", bought: "샀습니다. 바로 데려가거나 옷장에서 데려갈 수 있습니다." },
};
const SHOWING: Partial<Record<Goods, Showing>> = { laptop: "gear", vehicle: "ride", pet: "pet" };

export class Shop implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private slot: Goods = "top";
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
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look, ...this.world.inUse]);
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.stage.shut();
  }

  private get words() {
    return WORDS[SHOWING[this.slot] ?? "wear"];
  }

  private get trying(): Look {
    const { look } = this.world;
    return this.picked && this.slot !== "pet" ? putOn(look, this.slot, this.picked) : look;
  }

  private isUsing(name: string) {
    const { world, slot } = this;
    return (slot === "pet" ? world.activePet : wornIn(world.look, slot)) === name;
  }

  private use(name: string) {
    const { world, slot } = this;
    return slot === "pet" ? world.walkPet(name) : world.wear(putOn(world.look, slot, name));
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
    dyeShelf(this.shell, "hair", this.world.look.hair_color);
    dyeShelf(this.shell, "vehicle", this.world.look.vehicle_color);
    this.draw();
  }

  private draw(at = 0) {
    const { shell, world, slot } = this;
    const goods = fitting(this.closet, slot, world.look.body).sort((a, b) => priceOf(slot, a.name) - priceOf(slot, b.name));
    let refresh = () => {};
    this.shell.show(
      {
        title: TITLE,
        calm: CALM,
        tabs: {
          items: GOODS.filter((each) => each !== "body").map((each) => ({ key: each, title: SLOT_TITLES[each], icon: "tab_" + each })),
          at: slot,
          pick: (each) => {
            this.slot = each as Goods;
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
            large: slot in SHOWING,
            graded: true,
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
    const right = SHUT - 18;
    this.purse.add([coin.setOrigin(0, 0.5).setPosition(right - amount.width - 36, LINE), amount.setOrigin(0, 0.5).setPosition(right - amount.width, LINE)]);

    this.label.removeAll(true);
    const name = text(shell, picked ? wearName(slot, picked) : this.words.ask, { size: SIZE.body, bold: true, width: STAGE.w });
    this.label.add(name);
    if (picked) {
      const price = priceOf(slot, picked);
      const owned = world.owns(slot, picked);
      const short = price - world.points;
      const words = owned ? "이미 가진 상품입니다." : short > 0 ? `${price}포인트 (${short} 모자람)` : `${price}포인트`;
      const y = name.height + 6;
      this.label.add([icon(shell, owned ? "tick" : "coin").setPosition(0, y), text(shell, words, { size: SIZE.small }).setPosition(36, y)]);
      this.deal.setWords(owned ? this.words.use : "사기").setOff(this.isBusy || (owned ? this.isUsing(picked) : short > 0));
    } else {
      this.deal.setWords("사기").setOff(true);
    }
    void this.stage.show(this.trying, SHOWING[slot], picked ?? world.activePet);
  }

  private async trade() {
    const { world, slot, picked, shell } = this;
    if (!picked || this.isBusy) return;
    const owned = world.owns(slot, picked);
    this.isBusy = true;
    this.reflect();
    let words = owned ? this.words.used : this.words.bought;
    try {
      await (owned ? this.use(picked) : world.buy(slot, picked));
    } catch (error) {
      words = describeError(error).message;
    }
    this.isBusy = false;
    if (this.isShut) return;
    this.draw(shell.at);
    shell.say(words);
  }
}
