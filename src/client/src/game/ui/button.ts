import * as Phaser from "phaser";
import { hover } from "../sounds";
import { clip, icon, text } from "./flow";
import { Skin } from "./skin";
import { onTap } from "./tap";
import { ACCENT, CREAM, FADED, INK, SIZE, ceil3 } from "./theme";
import { PX } from "../size";

export type Wear = "wood" | "main" | "red";

export interface ButtonLook {
  look?: Wear;
  icon?: string;
  scale?: number;
  width?: number;
  height?: number;
  size?: number;
  on?: boolean;
  off?: boolean;
  paint?: string;
}

const tint = (color: string) => Phaser.Display.Color.HexStringToColor(color).color;

function isEntering(skin: Skin, { camera, prevPosition, isDown, wasTouch }: Phaser.Input.Pointer) {
  if (isDown || wasTouch) return false;
  const { x, y } = camera.getWorldPoint(prevPosition.x, prevPosition.y);
  return !skin.getBounds().contains(x, y);
}

export class Button extends Phaser.GameObjects.Container {
  readonly skin: Skin;
  private readonly label: Phaser.GameObjects.Text | null;
  private readonly sign: Phaser.GameObjects.Image | null;
  private readonly look: Wear;
  private hovered = false;
  private pressed = false;
  private chosen: boolean;
  private disabled: boolean;

  constructor(scene: Phaser.Scene, words: string, done: (pointer: Phaser.Input.Pointer) => void, options: ButtonLook = {}) {
    super(scene);
    const { look = "wood", icon: name, scale = PX, size = SIZE.body, on = false, off = false, paint } = options;
    this.look = look;
    this.chosen = on;
    this.disabled = off;
    this.label = words ? text(scene, words, { size, bold: true }) : null;
    this.sign = name ? icon(scene, name, scale) : null;
    if (paint) this.sign?.setTintFill(tint(paint));
    const inner = (this.label?.width ?? 0) + (this.sign?.displayWidth ?? 0) + (this.label && this.sign ? 12 : 0);
    const width = ceil3(options.width ?? inner + 42);
    const height = ceil3(options.height ?? 54);
    if (this.label) clip(this.label, width - 24 - (this.sign ? this.sign.displayWidth + 12 : 0));
    this.skin = new Skin(scene, look, width, height);
    this.add([this.skin, ...(this.sign ? [this.sign] : []), ...(this.label ? [this.label] : [])]);
    this.setSize(width, height);
    const tap = (pointer: Phaser.Input.Pointer) => {
      if (!this.disabled) done(pointer);
    };
    onTap(this.skin, tap, () => this.disabled);
    this.skin.on("pointerover", (pointer: Phaser.Input.Pointer) => {
      if (!this.disabled && isEntering(this.skin, pointer)) hover(scene);
    });
    const watch = (event: string, change: () => void) =>
      this.skin.on(event, () => {
        change();
        this.refresh();
      });
    watch("pointerover", () => (this.hovered = true));
    watch("pointerout", () => (this.hovered = this.pressed = false));
    watch("pointerdown", () => (this.pressed = true));
    watch("pointerup", () => (this.pressed = false));
    this.refresh();
  }

  get isOff() {
    return this.disabled;
  }

  setOn(on: boolean) {
    if (on === this.chosen) return this;
    this.chosen = on;
    this.refresh();
    return this;
  }

  setOff(off: boolean) {
    if (off === this.disabled) return this;
    this.disabled = off;
    this.refresh();
    return this;
  }

  setWords(words: string) {
    this.label?.setText(words);
    this.refresh();
    return this;
  }

  private refresh() {
    if (!this.scene) return;
    const state = this.pressed ? "_down" : this.hovered ? "_hover" : "";
    this.skin.dress(this.disabled ? "off" : this.chosen ? "wood_on" : this.look + state);
    if (this.skin.input) this.skin.input.cursor = this.disabled ? "default" : "pointer";
    const sink = this.pressed && !this.disabled && !this.chosen ? PX : 0;
    const inner = (this.label?.width ?? 0) + (this.sign?.displayWidth ?? 0) + (this.label && this.sign ? 12 : 0);
    let x = Math.round((this.width - inner) / 2);
    if (this.sign) {
      this.sign.setPosition(x, Math.round((this.height - this.sign.displayHeight) / 2) + sink).setAlpha(this.disabled ? 0.6 : 1);
      x += this.sign.displayWidth + 12;
    }
    this.label?.setPosition(x, Math.round((this.height - this.label.height) / 2) + sink).setColor(this.disabled ? FADED : this.chosen ? ACCENT : this.look === "wood" ? INK : CREAM);
  }
}

export class Link extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, words: string, done: () => void, { width, size = SIZE.body, bold = true }: { width?: number; size?: number; bold?: boolean } = {}) {
    super(scene);
    const label = text(scene, words, { size, bold, color: ACCENT });
    if (width) clip(label, width);
    const line = new Phaser.GameObjects.Rectangle(scene, 0, label.height - 3, label.width, 2, tint(ACCENT)).setOrigin(0);
    this.add([label, line]).setSize(label.width, label.height);
    onTap(label, done);
    label.on("pointerover", () => {
      label.setColor(INK);
      line.setFillStyle(tint(INK)).setSize(label.width, 3);
    });
    label.on("pointerout", () => {
      label.setColor(ACCENT);
      line.setFillStyle(tint(ACCENT)).setSize(label.width, 2);
    });
  }
}
