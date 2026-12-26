import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { cue } from "../sounds";
import { closeField, Field, openedField } from "./field";
import { icon, text } from "./flow";
import { matches } from "./match";
import { ScrollArea } from "./scroll";
import { dropSkins, Skin } from "./skin";
import { onTap } from "./tap";
import { BARK, PALE, ceil3 } from "./theme";

const ROW = 51;
const ROWS = 9;
const EDGE = 6;
const SEARCH = 13;
const LEFT = 44;
const RIGHT = 36;

export type Option = readonly [value: string, label: string, aliases?: readonly string[]];

interface Corner {
  x: number;
  y: number;
}

type Build = (popup: PopupScene) => void;

export class PopupScene extends Phaser.Scene {
  isOpen = false;
  frame!: Phaser.GameObjects.Container;
  private build!: Build;
  private shut?: (forced: boolean) => void;
  private sticky = false;

  constructor() {
    super("popup");
  }

  create() {
    if (!this.isOpen) return;
    this.frame = this.add.container();
    const cover = new Phaser.GameObjects.Zone(this, 0, 0, WIDTH, HEIGHT).setOrigin(0).setInteractive();
    cover.on("pointerdown", () => this.dismiss());
    this.frame.add(cover);
    this.events.once("shutdown", () => dropSkins(this));
    this.input.setPollRate(100);
    this.scene.bringToTop();
    this.build(this);
  }

  show(from: Phaser.Scene, build: Build, shut?: (forced: boolean) => void, sticky = false) {
    this.isOpen = true;
    this.build = build;
    this.shut = shut;
    this.sticky = sticky;
    from.scene.launch("popup");
  }

  dismiss() {
    if (!this.isOpen || this.sticky) return;
    cue(this, "ui_click");
    this.close();
  }

  close(force = false) {
    if (!this.isOpen || (this.sticky && !force)) return;
    closeField();
    this.isOpen = false;
    this.shut?.(force);
    this.scene.stop();
  }
}

const popupOf = (scene: Phaser.Scene) => scene.scene.get("popup") as PopupScene;

export const openPopup = (scene: Phaser.Scene, build: Build, shut?: (forced: boolean) => void, sticky?: boolean) => {
  if (openedField()) closeField();
  popupOf(scene).show(scene, build, shut, sticky);
};

export function placeBeside({ x, y }: Corner, below: number, w: number, h: number) {
  const top = y + below + h <= HEIGHT - EDGE ? y + below : Math.max(EDGE, y - h);
  return { x: Phaser.Math.Clamp(x, EDGE, WIDTH - w - EDGE), y: Math.round(top) };
}

function widest(scene: Phaser.Scene, options: Option[]) {
  const long = options.map(([, label]) => label).sort((a, b) => b.length - a.length).slice(0, 5);
  return Math.max(0, ...long.map((label) => {
    const made = text(scene, label, { bold: true });
    const { width } = made;
    made.destroy();
    return width;
  }));
}

export function openMenu(scene: Phaser.Scene, at: Corner & { width: number; below: number }, options: Option[], value: string, done: (value: string) => void) {
  openPopup(scene, (popup) => {
    const searching = options.length > SEARCH;
    const head = searching ? 69 : 0;
    const width = ceil3(Math.min(WIDTH - EDGE * 2, Math.max(at.width, searching ? 330 : 0, LEFT + widest(popup, options) + RIGHT)));
    const height = ceil3(Math.min(options.length, ROWS) * ROW + head + EDGE * 2);
    const { x, y } = placeBeside(at, at.below, width, height);
    const skin = new Skin(popup, "field", width, height).setPosition(x, y).setInteractive();
    popup.frame.add(skin);
    const area = { x: x + EDGE, y: y + EDGE + head, w: width - EDGE * 2, h: height - head - EDGE * 2 };
    const list = new ScrollArea(popup, popup.frame, area);

    const fill = (word: string) => {
      list.box.removeAll(true);
      const found = options.filter(([, label, aliases = []]) => matches(word, [label, ...aliases]));
      found.forEach(([key, label], i) => {
        const back = new Phaser.GameObjects.Rectangle(popup, 0, i * ROW, area.w, ROW, PALE).setOrigin(0).setAlpha(key === value ? 1 : 0.001);
        const words = text(popup, label, { bold: key === value });
        words.setPosition(LEFT, Math.round(i * ROW + (ROW - words.height) / 2));
        list.box.add([back, words]);
        if (key === value) list.box.add(icon(popup, "tick", 3).setPosition(12, i * ROW + 15));
        back.on("pointerover", () => back.setAlpha(1));
        back.on("pointerout", () => back.setAlpha(key === value ? 1 : 0.001));
        onTap(back, () => {
          popup.close();
          done(key);
        });
      });
      if (!found.length) list.box.add(text(popup, "찾는 것이 없습니다.", { color: BARK }).setPosition(16, 12));
      list.setTall(found.length * ROW);
      const chosen = found.findIndex(([key]) => key === value);
      list.scrollTo(word ? 0 : (chosen - 3) * ROW);
    };

    if (searching) {
      const field = new Field(popup, { width: width - 24, hint: "이름으로 찾기", icon: "search", onChange: fill });
      popup.frame.add(field.setPosition(x + 12, y + 12));
      field.open();
    }
    fill("");
  });
}
