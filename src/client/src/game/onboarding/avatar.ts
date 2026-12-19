import * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { closetFile } from "../assets";
import { priceOf } from "../character/catalog";
import { BY_BODY, fitting, SLOT_TITLES, type ClosetFile } from "../character/closet";
import { starter, type Look } from "../character/look";
import { wearName } from "../character/names";
import { checkNickname } from "../data/server";
import { WIDTH } from "../size";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { trouble, waiting, type Flow } from "../ui/flow";
import { MAIN, MIDDLE_FOOT, type App, type Page, type WindowScene } from "../ui/window";
import { DyeRow, hairDye, skinDye } from "../windows/dyes";
import { drawShelf, dyeShelf } from "../windows/shelf";
import { LEFT, RACK, Stage, STAGE, TOP, UNDER } from "../windows/stage";
import type { World } from "../world/world";

const TITLE = "아바타 생성";
const TABS = ["hair", "top", "bottom"] as const;
const HAIRS = ["male_crop", "male_dandy", "male_parted", "female_pixie", "female_bob", "female_straight"];
const MAKE = 240;
const GENDER = 135;
const NAME_Y = UNDER + 69;
const NAME_MAX = 30;
const TAKEN = "이미 사용 중인 닉네임입니다.";

export interface AvatarSteps {
  back: () => void;
  create: (look: Look, nickname?: string) => Promise<void>;
  done: () => void;
  say: (words: string) => void;
  failed: (error: unknown) => void;
}

export class AvatarForm implements App {
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private stage!: Stage;
  private dyes!: DyeRow;
  private skins!: DyeRow;
  private trying!: Look;
  private tried: Record<string, Partial<Look>> = {};
  private tab: (typeof TABS)[number] = "hair";
  private isShut = false;
  private isSaving = false;
  private refresh = () => {};
  private making!: Button;
  private field?: Field;
  private nickname = "";
  private isWrong = false;

  constructor(
    private readonly world: World,
    private readonly steps: AvatarSteps,
  ) {}

  open(shell: WindowScene) {
    this.isShut = false;
    this.shell = shell;
    this.closet = closetFile(shell);
    const before = this.world.look;
    this.stage = new Stage(shell, this.closet, () => [before, this.world.look]);
    this.dyes = new DyeRow(shell, hairDye(() => this.trying, (color) => this.tint(color)));
    this.skins = new DyeRow(shell, skinDye(() => this.trying, (color) => this.paint(color)));
    void this.load();
  }

  shut() {
    if (this.isShut) return;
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
    this.trying ??= { ...this.world.look };
    dyeShelf(this.shell, this.trying.hair_color);
    this.draw();
  }

  private draw() {
    const page: Page = {
      title: TITLE,
      calm: "",
      back: () => {
        if (!this.isSaving) this.steps.back();
      },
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
    const bodies = this.world.me.has_character ? [] : this.closet.items.body;
    const genders = bodies.map(({ name }, i) =>
      new Button(shell, wearName("body", name), () => this.turnInto(name), { width: GENDER, on: name === this.trying.body }).setPosition(LEFT + i * (STAGE.w - GENDER), UNDER),
    );
    this.making = new Button(shell, "아바타 생성", () => void this.make(), { look: "main", width: MAKE, off: this.isSaving }).setPosition((WIDTH - MAKE) / 2, MIDDLE_FOOT);
    box.add([...genders, this.making]);
    this.field = this.world.me.has_character ? undefined : this.drawName(box);
    let y = this.skins.draw(box, RACK.x, TOP) + 15;
    if (this.tab === "hair") y = this.dyes.draw(box, RACK.x, y) + 15;
    else this.dyes.clear();
    return { x: RACK.x, y, w: RACK.w, h: MIDDLE_FOOT - 12 - y };
  }

  private drawName(box: Phaser.GameObjects.Container) {
    const field = new Field(this.shell, {
      width: STAGE.w,
      hint: "닉네임 입력",
      max: NAME_MAX,
      value: this.nickname,
      onChange: (words) => {
        this.nickname = words;
        this.mark(false);
      },
      onEnter: () => void this.make(),
    });
    field.setPosition(LEFT, NAME_Y).setWrong(this.isWrong);
    box.add(field);
    return field;
  }

  private mark(isWrong: boolean) {
    this.isWrong = isWrong;
    if (this.field?.scene) this.field.setWrong(isWrong);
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

  private paint(color: string) {
    this.trying.skin_color = color;
    this.reflect();
  }

  private reflect() {
    this.refresh();
    this.dyes.reflect();
    this.skins.reflect();
    void this.stage.show(this.trying);
  }

  private async make() {
    if (this.isSaving) return;
    const nickname = this.field ? this.nickname.trim() : undefined;
    if (nickname === "") return this.refuse("닉네임을 적어 주세요.");
    this.isSaving = true;
    this.making.setOff(true);
    try {
      if (nickname && !(await checkNickname(nickname))) return this.refuse(TAKEN);
      await this.steps.create({ ...this.trying }, nickname);
    } catch (error) {
      if (error instanceof ApiRequestError && error.body.code === "NICKNAME_TAKEN") return this.refuse(TAKEN);
      this.release();
      if (!this.isShut) this.steps.failed(error);
      return;
    }
    if (!this.isShut) this.steps.done();
  }

  private refuse(words: string) {
    this.release();
    if (this.isShut) return;
    this.mark(true);
    this.steps.say(words);
  }

  private release() {
    this.isSaving = false;
    if (!this.isShut) this.making.setOff(false);
  }
}
