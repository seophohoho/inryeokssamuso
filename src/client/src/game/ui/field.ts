import "../phaserGlobal";
import * as Phaser from "phaser";
import CanvasInput from "phaser3-rex-plugins/plugins/canvasinput.js";
import { Caret, LINE, plain, SLACK } from "./caret";
import { clip, icon, text } from "./flow";
import { Skin } from "./skin";
import { BARK, fontOf, INK, SIZE, ceil3 } from "./theme";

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

export function steerField(event: KeyboardEvent, closing: boolean, sending: boolean) {
  const field = active;
  if (!field) return false;
  if (closing) field.close();
  else if (!(sending && field.enter()) && !(event.code === "Tab" && field.hop(event.shiftKey ? -1 : 1))) return true;
  event.preventDefault();
  return true;
}

const fieldsIn = (box: Phaser.GameObjects.Container): Field[] =>
  box.list.flatMap((one) => (one instanceof Field ? [one] : one instanceof Phaser.GameObjects.Container ? fieldsIn(one) : []));

export class Field extends Phaser.GameObjects.Container {
  private readonly editor: CanvasInput;
  private readonly caret: Caret;
  private readonly skin: Skin;
  private readonly hint: Phaser.GameObjects.Text;
  private readonly area: boolean;
  private readonly inner: number;
  private words: string;
  private owed: string[] = [];
  private returned = "";
  private wrong = false;

  constructor(
    scene: Phaser.Scene,
    private readonly options: FieldLook,
  ) {
    super(scene);
    const { area = false, hint = "", max, center = false } = options;
    const value = plain(options.value ?? "");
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
    this.hint.setPosition(left, area ? PAD - 6 : Math.round((height - this.hint.height) / 2));
    const top = area ? PAD - 13 : 0;
    const tall = area ? Math.floor((height - PAD) / LINE) * LINE + SLACK : height - 12;
    this.editor = new CanvasInput(scene, left, top, inner, tall, {
      textArea: area,
      text: value,
      maxLength: max,
      style: { fontFamily: fontOf(SIZE.body), fontSize: `${SIZE.body}px`, color: INK, backgroundColor: null },
      wrap: { lineHeight: LINE, maxLines: area ? 0 : 1, hAlign: center ? "center" : "left" },
      edit: { enterClose: false },
      onOpen: () => this.opened(),
      onClose: () => this.closed(),
      onUpdate: (next: string) => this.changed(next),
    } as unknown as CanvasInput.IConfig);
    this.editor.setOrigin(0);
    this.caret = new Caret(scene, this.editor, area).on("composed", () => this.repay());
    sign?.setPosition(PAD, Math.round((height - sign.displayHeight) / 2));
    this.add([this.skin, ...(sign ? [sign] : []), this.hint, this.caret.shade, this.editor, this.caret]).setSize(width, height);
    Object.assign(this.editor.input!, { cursor: "text", customHitArea: true, hitArea: new Phaser.Geom.Rectangle(-left, -top, width, height) });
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
    this.returned = "";
    this.words = plain(value);
    this.editor.setText(this.words);
    this.hint.setVisible(!value && !this.isOpen);
    return this;
  }

  giveBack(words: string) {
    this.owed.push(words);
    this.repay();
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

  enter() {
    if (this.area) return false;
    this.caret.flush();
    this.options.onEnter?.(this.words);
    return true;
  }

  hop(step: 1 | -1) {
    let top = this.parentContainer;
    while (top.parentContainer) top = top.parentContainer;
    const fields = fieldsIn(top);
    if (fields.length > 1) {
      this.caret.flush();
      this.close();
      const next = fieldsIn(top).at((fields.indexOf(this) + step) % fields.length)?.open();
      if (next) top.emit("reveal", next);
    }
    return true;
  }

  private repay() {
    if (!this.owed.length || this.caret.isComposing) return;
    if (this.isOpen) this.caret.flush();
    const kept = this.words.startsWith(this.returned) ? this.returned : "";
    const returned = [kept, ...this.owed.splice(0)].filter(Boolean).join(" ");
    const next = [returned, this.words.slice(kept.length).trimStart()].filter(Boolean).join(" ");
    if (this.isOpen) this.caret.refill(next);
    else this.setValue(next);
    this.returned = returned;
  }

  private dress() {
    this.skin.dress(this.wrong ? "field_wrong" : this.isOpen ? "field_focus" : "field");
  }

  private opened() {
    active = this;
    this.caret.start();
    this.hint.setVisible(false);
    this.dress();
    this.options.onOpen?.();
  }

  private closed() {
    if (active === this) active = null;
    if (this.caret.scene) this.caret.stop();
    if (!this.skin.scene) return;
    this.repay();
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
