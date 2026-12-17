import "../phaserGlobal";
import * as Phaser from "phaser";
import CanvasInput from "phaser3-rex-plugins/plugins/canvasinput.js";
import { clip, icon, text } from "./flow";
import { Skin } from "./skin";
import { BARK, CREAM, fontOf, INK, SIZE, ceil3 } from "./theme";

export interface FieldLook {
  width: number;
  height?: number;
  area?: boolean;
  hint?: string;
  max?: number;
  icon?: string;
  value?: string;
  center?: boolean;
  onChange?: (value: string) => void;
  onEnter?: (value: string) => void;
  onOpen?: () => void;
  onDone?: (value: string) => void;
}

const PAD = 14;

let active: Field | null = null;

export const openedField = () => active;
export const closeField = () => active?.close();

export class Field extends Phaser.GameObjects.Container {
  private readonly editor: CanvasInput;
  private readonly skin: Skin;
  private readonly hint: Phaser.GameObjects.Text;
  private readonly area: boolean;
  private readonly inner: number;
  private words: string;
  private wrong = false;

  constructor(
    scene: Phaser.Scene,
    private readonly options: FieldLook,
  ) {
    super(scene);
    const { area = false, hint = "", max, value = "", center = false } = options;
    const width = ceil3(options.width);
    const height = ceil3(options.height ?? (area ? 168 : 57));
    const sign = options.icon ? icon(scene, options.icon) : null;
    const left = PAD + (sign ? sign.displayWidth + 12 : 0);
    const inner = width - left - PAD;
    this.area = area;
    this.inner = inner;
    this.words = value;
    this.skin = new Skin(scene, "field", width, height);
    this.hint = text(scene, hint, { color: BARK, width: area ? inner : undefined });
    if (!area) clip(this.hint, inner);
    this.hint.setPosition(left, area ? PAD : Math.round((height - this.hint.height) / 2));
    this.editor = new CanvasInput(scene, left, area ? PAD - 4 : 0, inner, height - (area ? PAD * 2 - 8 : 12), {
      textArea: area,
      text: value,
      maxLength: max,
      style: { fontFamily: fontOf(SIZE.body), fontSize: `${SIZE.body}px`, color: INK, backgroundColor: null },
      cursorStyle: { backgroundColor: INK, color: CREAM },
      wrap: { lineHeight: Math.round(SIZE.body * 1.4), hAlign: center ? "center" : "left" },
      edit: { enterClose: false },
      onOpen: () => this.opened(),
      onClose: () => this.closed(),
      onUpdate: (next: string) => this.changed(next),
    } as unknown as CanvasInput.IConfig);
    this.editor.setOrigin(0);
    sign?.setPosition(PAD, Math.round((height - sign.displayHeight) / 2));
    this.add([this.skin, ...(sign ? [sign] : []), this.hint, this.editor]).setSize(width, height);
    this.skin.setInteractive({ cursor: "text" }).on("pointerup", () => this.open());
    if (this.editor.input) this.editor.input.cursor = "text";
    this.hint.setVisible(!value);
  }

  get value() {
    return this.words;
  }

  get isOpen() {
    return this.editor.isOpened;
  }

  open() {
    this.editor.open();
    return this;
  }

  close() {
    this.editor.close();
    return this;
  }

  setValue(value: string) {
    this.words = value;
    this.editor.setText(value);
    this.hint.setVisible(!value && !this.isOpen);
    return this;
  }

  setHint(hint: string) {
    this.hint.setText(hint);
    if (!this.area) clip(this.hint, this.inner);
    return this;
  }

  setWrong(wrong: boolean) {
    this.wrong = wrong;
    this.dress();
    return this;
  }

  press(event: KeyboardEvent) {
    if (event.code === "Escape") this.close();
    else if (event.key === "Enter" && !this.area) this.options.onEnter?.(this.words);
  }

  private dress() {
    this.skin.dress(this.wrong ? "field_wrong" : this.isOpen ? "field_focus" : "field");
  }

  private opened() {
    active = this;
    this.hint.setVisible(false);
    this.dress();
    this.options.onOpen?.();
  }

  private closed() {
    if (active === this) active = null;
    if (!this.skin.scene) return;
    this.hint.setVisible(!this.words);
    this.dress();
    this.options.onDone?.(this.words);
  }

  private changed(next: string) {
    if (next === this.words || !this.isOpen) return;
    this.words = next;
    this.options.onChange?.(next);
  }
}
