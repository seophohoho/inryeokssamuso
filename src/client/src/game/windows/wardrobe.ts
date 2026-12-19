import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { BARE, fitting, SLOTS, SLOT_TITLES, type ClosetFile, type Slot } from "../character/closet";
import { sameLook, type Look } from "../character/look";
import { wearName } from "../character/names";
import { Button } from "../ui/button";
import { trouble, waiting, type Flow } from "../ui/flow";
import { SIZE, SOFT } from "../ui/theme";
import { MAIN, type App, type Page, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { DyeRow, hairDye, skinDye } from "./dyes";
import { drawShelf, dyeShelf } from "./shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER } from "./stage";

const TITLE = "옷장";
const CALM = "입기를 눌러야 갈아입습니다. 새 옷은 상점에서 살 수 있습니다.";
const UNDO = 138;

export class Wardrobe implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private trying!: Look;
  private slot: Slot = "top";
  private room = 0;
  private isShut = false;
  private isSaving = false;
  private refresh = () => {};
  private wearing!: Button;
  private undoing!: Button;
  private dyes!: DyeRow;
  private skins!: DyeRow;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.closet = closetFile(shell);
    const before = this.world.look;
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look, ...this.world.inUse]);
    this.dyes = new DyeRow(shell, hairDye(() => this.trying, (color) => this.tint(color)));
    this.skins = new DyeRow(shell, skinDye(() => this.trying, (color) => this.paint(color)));
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.stage.shut();
  }

  private async load() {
    if (!this.world.isLoaded) {
      this.shell.show({ title: TITLE, calm: CALM, body: waiting });
      try {
        await this.world.load(this.closet);
      } catch (error) {
        if (!this.isShut) this.shell.show({ title: TITLE, calm: CALM, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
        return;
      }
      if (this.isShut) return;
    }
    this.trying = { ...this.world.look };
    dyeShelf(this.shell, this.trying.hair_color);
    this.draw();
  }

  private draw() {
    const page: Page = {
      title: TITLE,
      calm: CALM,
      tabs: {
        items: SLOTS.map((slot) => ({ key: slot, title: SLOT_TITLES[slot], icon: "tab_" + slot })),
        at: this.slot,
        pick: (slot) => {
          this.slot = slot as Slot;
          this.draw();
        },
      },
      fixed: (box) => {
        this.stage.draw(box);
        this.wearing = new Button(this.shell, "입기", () => void this.wear(), { look: "main", width: STAGE.w - UNDO - 9 }).setPosition(LEFT, UNDER);
        this.undoing = new Button(this.shell, "되돌리기", () => this.undo(), { width: UNDO }).setPosition(LEFT + STAGE.w - UNDO, UNDER);
        box.add([this.wearing, this.undoing]);
        return this.drawRack(box);
      },
      body: (flow) => this.drawShelf(flow),
    };
    this.shell.show(page);
    this.reflect();
  }

  private drawRack(box: Phaser.GameObjects.Container) {
    let y = TOP;
    if (this.slot === "hair") y = this.dyes.draw(box, RACK.x, y) + 15;
    else this.dyes.clear();
    if (this.slot === "body") y = this.skins.draw(box, RACK.x, y) + 15;
    else this.skins.clear();
    this.room = MAIN.y + MAIN.h - y;
    return { x: RACK.x, y, w: RACK.w, h: this.room };
  }

  private drawShelf(flow: Flow) {
    const { slot, closet, trying, world } = this;
    this.refresh = () => {};
    if (slot === "body") return;
    const owned = fitting(closet, slot, trying.body).filter(({ name }) => world.owns(slot, name) || name === trying[slot]);
    this.refresh = drawShelf(flow, {
      shell: this.shell,
      slot,
      body: trying.body,
      names: [...(BARE[slot] ? [null] : []), ...owned.map(({ name }) => name)],
      tall: this.room,
      large: slot === "laptop",
      chosen: () => this.trying[slot],
      pick: (name) => {
        this.trying[slot] = name;
        this.reflect();
      },
      tip: (words, name) => {
        words.text(name ? wearName(slot, name) : BARE[slot]!, { bold: true });
        words.text(name === world.look[slot] ? (slot === "laptop" ? "지금 쓰고 있습니다." : "지금 입고 있습니다.") : SLOT_TITLES[slot], { size: SIZE.small, color: SOFT }, 3);
      },
    });
  }

  private tint(color: string | null) {
    this.trying.hair_color = color;
    dyeShelf(this.shell, color);
    this.reflect();
  }

  private paint(color: string) {
    this.trying.skin_color = color;
    this.reflect();
  }

  private reflect() {
    const { trying } = this;
    const same = sameLook(trying, this.world.look) || this.isSaving;
    this.wearing.setOff(same);
    this.undoing.setOff(same);
    this.refresh();
    this.dyes.reflect();
    this.skins.reflect();
    void this.stage.show(trying, this.slot === "laptop");
  }

  private undo() {
    this.trying = { ...this.world.look };
    dyeShelf(this.shell, this.trying.hair_color);
    this.draw();
  }

  private async wear() {
    this.isSaving = true;
    this.reflect();
    try {
      await this.world.wear({ ...this.trying });
      if (!this.isShut) this.shell.close();
    } catch (error) {
      this.isSaving = false;
      if (this.isShut) return;
      this.reflect();
      this.shell.say(describeError(error).message);
    }
  }
}
