import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { BARE, fitting, GOODS, SLOT_TITLES, type ClosetFile, type Goods } from "../character/closet";
import { putOn, sameLook, wornIn, type Look } from "../character/look";
import { wearName } from "../character/names";
import { Button } from "../ui/button";
import { trouble, waiting, type Flow } from "../ui/flow";
import { SIZE, SOFT } from "../ui/theme";
import { MAIN, type App, type Page, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { carDye, DyeRow, hairDye, skinDye } from "./dyes";
import { openPetName } from "./petname";
import { drawShelf, dyeShelf } from "./shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER, type Showing } from "./stage";

const TITLE = "옷장";
const SHOWING: Partial<Record<Goods, Showing>> = { laptop: "gear", vehicle: "ride", pet: "pet" };
const IN_USE: Partial<Record<Goods, string>> = { laptop: "지금 쓰고 있습니다.", vehicle: "지금 타고 있습니다.", pet: "지금 데리고 있습니다." };
const CALM = "입기를 눌러야 갈아입습니다. 새 옷은 상점에서 살 수 있습니다.";
const UNDO = 138;
const NAMING = 66;

export class Wardrobe implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private trying!: Look;
  private pet: string | null = null;
  private slot: Goods = "top";
  private room = 0;
  private isShut = false;
  private isSaving = false;
  private refresh = () => {};
  private wearing!: Button;
  private undoing!: Button;
  private naming: Button | null = null;
  private dyes!: DyeRow;
  private skins!: DyeRow;
  private coats!: DyeRow;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.closet = closetFile(shell);
    const before = this.world.look;
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look, ...this.world.inUse]);
    this.dyes = new DyeRow(shell, hairDye(() => this.trying, (color) => this.tint(color)));
    this.skins = new DyeRow(shell, skinDye(() => this.trying, (color) => this.paint(color)));
    this.coats = new DyeRow(shell, carDye(() => this.trying, (color) => this.coat(color)));
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.stage.shut();
  }

  private async load() {
    if (!this.world.isLoaded || this.world.isChanging) {
      this.shell.show({ title: TITLE, calm: CALM, body: waiting });
      try {
        await this.world.load(this.closet);
      } catch (error) {
        if (!this.isShut) this.shell.show({ title: TITLE, calm: CALM, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
        return;
      }
      if (this.isShut) return;
    }
    this.undo();
  }

  private dye() {
    dyeShelf(this.shell, "hair", this.trying.hair_color);
    dyeShelf(this.shell, "vehicle", this.trying.vehicle_color);
  }

  private draw() {
    const page: Page = {
      title: TITLE,
      calm: CALM,
      tabs: {
        items: GOODS.map((slot) => ({ key: slot, title: SLOT_TITLES[slot], icon: "tab_" + slot })),
        at: this.slot,
        pick: (slot) => {
          this.slot = slot as Goods;
          this.draw();
        },
      },
      fixed: (box) => {
        this.stage.draw(box);
        this.wearing = new Button(this.shell, "입기", () => void this.wear(), { look: "main", width: STAGE.w - UNDO - 9 }).setPosition(LEFT, UNDER);
        this.undoing = new Button(this.shell, "되돌리기", () => this.undo(), { width: UNDO }).setPosition(LEFT + STAGE.w - UNDO, UNDER);
        box.add([this.wearing, this.undoing]);
        this.naming = this.slot === "pet" ? new Button(this.shell, "이름 짓기", () => this.name(), { width: STAGE.w }).setPosition(LEFT, UNDER + NAMING) : null;
        if (this.naming) box.add(this.naming);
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
    if (this.slot === "vehicle") y = this.coats.draw(box, RACK.x, y) + 15;
    else this.coats.clear();
    this.room = MAIN.y + MAIN.h - y;
    return { x: RACK.x, y, w: RACK.w, h: this.room };
  }

  private drawShelf(flow: Flow) {
    const { slot, closet, trying, world } = this;
    this.refresh = () => {};
    if (slot === "body") return;
    const owned = fitting(closet, slot, trying.body).filter(({ name }) => world.owns(slot, name) || (slot !== "pet" && name === trying[slot]));
    this.refresh = drawShelf(flow, {
      shell: this.shell,
      slot,
      body: trying.body,
      names: [...(BARE[slot] ? [null] : []), ...owned.map(({ name }) => name)],
      tall: this.room,
      large: slot in SHOWING,
      graded: true,
      chosen: () => (slot === "pet" ? this.pet : wornIn(this.trying, slot)),
      pick: (name) => {
        if (slot === "pet") this.pet = name;
        else this.trying = putOn(this.trying, slot, name);
        this.reflect();
      },
      tip: (words, name) => {
        const nickname = slot === "pet" && name ? world.petOf(name)?.nickname : null;
        const isUsed = name === (slot === "pet" ? world.activePet : wornIn(world.look, slot));
        const used = slot === "pet" && !name ? "지금 데리고 있지 않습니다." : (IN_USE[slot] ?? "지금 입고 있습니다.");
        words.text(nickname ?? (name ? wearName(slot, name) : BARE[slot]!), { bold: true });
        words.text(isUsed ? used : nickname ? wearName(slot, name!) : SLOT_TITLES[slot], { size: SIZE.small, color: SOFT }, 3);
      },
    });
  }

  private tint(color: string | null) {
    this.trying.hair_color = color;
    this.dye();
    this.reflect();
  }

  private coat(color: string | null) {
    this.trying.vehicle_color = color;
    this.dye();
    this.reflect();
  }

  private paint(color: string) {
    this.trying.skin_color = color;
    this.reflect();
  }

  private reflect() {
    const { trying } = this;
    const same = (sameLook(trying, this.world.look) && this.pet === this.world.activePet) || this.isSaving;
    this.wearing.setOff(same);
    this.undoing.setOff(same);
    this.naming?.setOff(!this.pet || this.isSaving);
    this.refresh();
    this.dyes.reflect();
    this.skins.reflect();
    this.coats.reflect();
    void this.stage.show(trying, SHOWING[this.slot], this.pet);
  }

  private undo() {
    this.trying = { ...this.world.look };
    this.pet = this.world.activePet;
    this.dye();
    this.draw();
  }

  private name() {
    const { shell, world, pet } = this;
    if (!pet) return;
    openPetName(shell, world, pet, (words) => {
      if (!this.isShut) shell.say(words);
    });
  }

  private async wear() {
    const { world, trying, pet } = this;
    this.isSaving = true;
    this.reflect();
    try {
      if (!sameLook(trying, world.look)) await world.wear({ ...trying });
      if (pet !== world.activePet) await world.walkPet(pet);
      if (!this.isShut) this.shell.close();
    } catch (error) {
      this.isSaving = false;
      if (this.isShut) return;
      this.reflect();
      this.shell.say(describeError(error).message);
    }
  }
}
