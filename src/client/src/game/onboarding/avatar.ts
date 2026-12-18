import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { priceOf } from "../character/catalog";
import { BY_BODY, fitting, SLOT_TITLES, type ClosetFile } from "../character/closet";
import { starter, type Look } from "../character/look";
import { wearName } from "../character/names";
import { WIDTH } from "../size";
import { Button } from "../ui/button";
import { trouble, waiting, type Flow } from "../ui/flow";
import { MAIN, MIDDLE_FOOT, type App, type Page, type WindowScene } from "../ui/window";
import { DyeRow } from "../windows/dyes";
import { drawShelf, dyeShelf } from "../windows/shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER } from "../windows/stage";
import type { World } from "../world/world";

const TITLE = "아바타 생성";
const TABS = ["hair", "top", "bottom"] as const;
const HAIRS = ["male_crop", "male_dandy", "male_parted", "female_pixie", "female_bob", "female_straight"];
const MAKE = 240;
const GENDER = 135;

export interface AvatarSteps {
  back?: () => void;
  saved: () => void;
  done: () => void;
  failed: (words: string) => void;
}

export class AvatarForm implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private dyes!: DyeRow;
  private trying!: Look;
  private tried: Record<string, Partial<Look>> = {};
  private tab: (typeof TABS)[number] = "hair";
  private isShut = false;
  private isSaving = false;
  private refresh = () => {};
  private making!: Button;

  constructor(
    private readonly world: World,
    private readonly steps: AvatarSteps,
  ) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.closet = closetFile(shell);
    const before = this.world.look;
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look]);
    this.dyes = new DyeRow(shell, () => this.trying, (color) => this.tint(color));
    void this.load();
  }

  shut() {
    this.isShut = true;
    this.stage.shut();
  }

  private async load() {
    if (!this.world.isLoaded) {
      const head = { title: TITLE, calm: "", back: this.steps.back };
      this.shell.show({ ...head, body: waiting });
      try {
        await this.world.load(this.closet);
      } catch (error) {
        if (!this.isShut) this.shell.show({ ...head, body: (flow) => trouble(flow, describeError(error).message, "다시 시도", () => void this.load()) });
        return;
      }
      if (this.isShut) return;
    }
    this.trying = { ...this.world.look };
    dyeShelf(this.shell, this.trying.hair_color);
    this.draw();
  }

  private draw() {
    const { back } = this.steps;
    const page: Page = {
      title: TITLE,
      calm: "",
      back:
        back &&
        (() => {
          if (!this.isSaving) back();
        }),
      tabs: {
        items: TABS.map((slot) => ({ key: slot, title: SLOT_TITLES[slot], icon: "tab_" + slot })),
        at: this.tab,
        pick: (tab) => {
          this.tab = tab as (typeof TABS)[number];
          this.draw();
        },
      },
      fixed: (box) => this.drawSides(box),
      body: (flow) => this.drawChoices(flow),
    };
    this.shell.show(page);
    this.reflect();
  }

  private drawSides(box: Phaser.GameObjects.Container) {
    const { shell } = this;
    this.stage.draw(box);
    const genders = this.closet.items.body.map(({ name }, i) =>
      new Button(shell, wearName("body", name), () => this.turnInto(name), { width: GENDER, on: name === this.trying.body }).setPosition(LEFT + i * (STAGE.w - GENDER), UNDER),
    );
    this.making = new Button(shell, "아바타 생성", () => void this.make(), { look: "main", width: MAKE, off: this.isSaving }).setPosition((WIDTH - MAKE) / 2, MIDDLE_FOOT);
    box.add([...genders, this.making]);
    let y = TOP;
    if (this.tab === "hair") y = this.dyes.draw(box, RACK.x, y) + 15;
    else this.dyes.clear();
    return { x: RACK.x, y, w: RACK.w, h: MIDDLE_FOOT - 12 - y };
  }

  private drawChoices(flow: Flow) {
    const { tab, closet, trying } = this;
    const names = fitting(closet, tab, trying.body)
      .map(({ name }) => name)
      .filter((name) => priceOf(tab, name) === 0 && (tab !== "hair" || HAIRS.includes(name)));
    this.refresh = drawShelf(flow, {
      shell: this.shell,
      slot: tab,
      body: trying.body,
      names,
      tall: 0,
      large: true,
      chosen: () => this.trying[tab],
      pick: (name) => {
        this.trying[tab] = name;
        this.reflect();
      },
      tip: (words, name) => words.text(wearName(tab, name!), { bold: true }),
    });
  }

  private turnInto(body: string) {
    const { trying } = this;
    if (body === trying.body) return;
    this.tried[trying.body] = Object.fromEntries(BY_BODY.map((key) => [key, trying[key]]));
    Object.assign(trying, this.tried[body] ?? starter(this.closet, body), { body });
    this.draw();
  }

  private tint(color: string | null) {
    this.trying.hair_color = color;
    dyeShelf(this.shell, color);
    this.reflect();
  }

  private reflect() {
    this.refresh();
    this.dyes.reflect();
    void this.stage.show(this.trying);
  }

  private async make() {
    this.isSaving = true;
    this.making.setOff(true);
    try {
      await this.world.wear({ ...this.trying });
    } catch (error) {
      this.isSaving = false;
      if (this.isShut) return;
      this.making.setOff(false);
      this.steps.failed(describeError(error).message);
      return;
    }
    this.steps.saved();
    if (!this.isShut) this.steps.done();
  }
}
