import * as Phaser from "phaser";
import type CanvasInput from "phaser3-rex-plugins/plugins/canvasinput.js";
import { PX } from "../size";
import { BLUE, INK, SIZE } from "./theme";

export const LINE = Math.round(SIZE.body * 1.4);
export const SLACK = 6;

const RISE = 22;
const BLINK = 530;
const GLOW = 0.3;
const BREAK = 9;
const TICK = 50;
const REACH = LINE * 3;

const letters = new Intl.Segmenter("ko", { granularity: "grapheme" });
const words = new Intl.Segmenter("ko", { granularity: "word" });

export const plain = (text: string) => text.replace(/\r\n?/g, "\n").replaceAll("\f", " ");

type Char = ReturnType<CanvasInput["getCharChildren"]>[number] & { readonly text: string; setText(text: string): unknown };
type Unit = "letter" | "word" | "paragraph";

interface Row {
  start: number;
  end: number;
  soft: boolean;
}

interface Spot {
  index: number;
  tail: boolean;
}

interface Span {
  start: number;
  end: number;
  tail: boolean;
}

interface Grip {
  pointer: Phaser.Input.Pointer;
  unit: Unit;
  from: Span;
  dx: number;
  dy: number;
  x: number;
  y: number;
  since: number;
}

interface Editor extends CanvasInput {
  readonly textEdit: { readonly node?: HTMLInputElement | HTMLTextAreaElement };
  readonly characterCountOfLines: number[];
  textOX: number;
  textOY: number;
  dirty: boolean;
  updateEditor(): this;
}

export class Caret extends Phaser.GameObjects.Rectangle {
  readonly shade: Phaser.GameObjects.Graphics;
  private readonly editor: Editor;
  private chars: Char[] = [];
  private rows: Row[] = [];
  private spot: Spot = { index: -1, tail: false };
  private goal: number | null = null;
  private top = 0;
  private since = 0;
  private grip: Grip | null = null;
  private busy = false;

  constructor(
    scene: Phaser.Scene,
    editor: CanvasInput,
    private readonly area: boolean,
  ) {
    super(scene, 0, 0, PX, SIZE.body, Phaser.Display.Color.HexStringToColor(INK).color);
    this.setOrigin(0).setVisible(false);
    this.editor = editor as Editor;
    this.shade = new Phaser.GameObjects.Graphics(scene);
    this.editor.cursorMoveUp = this.editor.cursorMoveDown = () => this.editor;
    this.editor
      .off("pointerdown")
      .off("pointermove")
      .on("pointerdown", (pointer: Phaser.Input.Pointer, x: number, y: number) => this.hold(pointer, x, y))
      .on("textchange", (text: string) => this.knit(text));
    this.knit(this.editor.text);
    if (!area) return;
    this.editor.on("wheel", (pointer: Phaser.Input.Pointer, _dx: number, dy: number, _dz: number, event: Phaser.Types.Input.EventData) => {
      const before = this.top;
      this.scrollTo(before + (dy * (pointer.event as WheelEvent).deltaMode * 32 || dy));
      if (this.top !== before) event.stopPropagation();
    });
  }

  start() {
    this.spot = { index: -1, tail: false };
    this.busy = false;
    const node = this.editor.textEdit.node!;
    node.addEventListener("keydown", (event) => this.press(event as KeyboardEvent));
    node.addEventListener("compositionstart", () => (this.busy = true));
    node.addEventListener("compositionend", () => (this.busy = false));
    node.addEventListener("input", () => {
      const { value, selectionStart, selectionEnd } = node;
      if (plain(value) === value) return;
      node.value = plain(value);
      node.setSelectionRange(selectionStart, selectionEnd);
    });
    this.scene.events.on("postupdate", this.follow, this);
  }

  stop() {
    this.scene.events.off("postupdate", this.follow, this);
    this.grip = null;
    this.busy = false;
    this.shade.clear();
    this.setVisible(false);
  }

  flush() {
    this.editor.updateEditor();
  }

  get isComposing() {
    return this.busy;
  }

  afterComposing(done: () => void) {
    this.editor.textEdit.node!.addEventListener("compositionend", done, { once: true });
  }

  prepend(text: string) {
    const node = this.editor.textEdit.node!;
    const { value, selectionStart, selectionEnd } = node;
    const added = value ? `${text} ` : text;
    node.setRangeText(added, 0, 0);
    node.setSelectionRange(selectionStart! + added.length, selectionEnd! + added.length);
    this.flush();
  }

  private get focus() {
    const { selectionStart, selectionEnd, selectionDirection } = this.editor.textEdit.node!;
    return (selectionDirection === "backward" ? selectionStart : selectionEnd) ?? 0;
  }

  private get anchor() {
    const { selectionStart, selectionEnd } = this.editor.textEdit.node!;
    return (this.focus === selectionStart ? selectionEnd : selectionStart) ?? 0;
  }

  private knit(text: string) {
    const chars = this.editor.getCharChildren(false) as Char[];
    let changed = false;
    const write = (at: number, letter: string) => {
      if (chars[at].text === letter) return;
      chars[at].setText(letter);
      changed = true;
    };
    for (const { segment, index } of letters.segment(text)) {
      write(index, segment);
      for (let at = index + 1; at < index + segment.length; at += 1) write(at, "");
    }
    if (changed) this.editor.runWrap();
    this.lay();
    this.settle();
  }

  private lay() {
    this.chars = this.editor.getCharChildren() as Char[];
    let start = 0;
    this.rows = this.editor.characterCountOfLines.map((count, at, all) => {
      const last = start + count - 1;
      const soft = at < all.length - 1 && this.chars[last].text !== "\n";
      const row = { start, end: soft ? last + 1 : last, soft };
      start += count;
      return row;
    });
  }

  private read() {
    this.lay();
    const index = this.focus;
    if (index === this.spot.index) return false;
    this.spot = { index, tail: false };
    this.goal = null;
    return true;
  }

  private rowOf({ index, tail }: Spot) {
    let at = this.rows.length - 1;
    while (at > 0 && this.rows[at].start > index) at -= 1;
    return tail && at > 0 && this.rows[at].start === index && this.rows[at - 1].soft ? at - 1 : at;
  }

  private xOf({ index }: Spot, row: Row) {
    if (row.soft && index === row.end) {
      const last = this.chars[index - 1];
      return last.x + last.width;
    }
    return this.chars[index].x;
  }

  private spotAt(at: number, x: number): Spot {
    const row = this.rows[at];
    for (let index = row.start; index < row.end; index += 1) {
      const char = this.chars[index];
      if (char.text && x < char.x + char.width / 2) return { index, tail: false };
    }
    return { index: row.end, tail: row.soft };
  }

  private select(anchor: number, spot: Spot) {
    this.editor.textEdit.node!.setSelectionRange(Math.min(anchor, spot.index), Math.max(anchor, spot.index), spot.index < anchor ? "backward" : "forward");
    this.spot = spot;
    this.show();
  }

  private move(spot: Spot, extend: boolean) {
    this.select(extend ? this.anchor : spot.index, spot);
  }

  private spanAt(x: number, y: number, unit: Unit): Span {
    if (this.editor.isOpened) this.editor.updateEditor();
    this.lay();
    this.goal = null;
    const at = Phaser.Math.Clamp(Math.floor((y + this.top - SLACK) / LINE), 0, this.rows.length - 1);
    const left = x - this.editor.textOX;
    if (unit === "letter") {
      const { index, tail } = this.spotAt(at, left);
      return { start: index, end: index, tail };
    }
    const { text } = this.editor;
    const row = this.rows[at];
    let index = row.start;
    while (index < row.end - 1 && left >= this.chars[index].x + this.chars[index].width) index += 1;
    if (unit === "paragraph") {
      const end = text.indexOf("\n", index);
      return { start: index ? text.lastIndexOf("\n", index - 1) + 1 : 0, end: end < 0 ? text.length : end, tail: false };
    }
    const word = row.start < row.end ? words.segment(text).containing(index) : undefined;
    return word ? { start: word.index, end: word.index + word.segment.length, tail: false } : { start: index, end: index, tail: false };
  }

  private hold(pointer: Phaser.Input.Pointer, x: number, y: number) {
    const { shiftKey, detail } = pointer.event as MouseEvent;
    const extend = shiftKey && this.editor.isOpened;
    const unit = extend || detail < 2 ? "letter" : detail === 2 ? "word" : "paragraph";
    const to = this.spanAt(x, y, unit);
    this.editor.open();
    const from = extend ? { start: this.anchor, end: this.anchor, tail: false } : to;
    this.grip = { pointer, unit, from, dx: x - pointer.x, dy: y - pointer.y, x: pointer.x, y: pointer.y, since: 0 };
    this.reach(from, to);
  }

  private reach(from: Span, to: Span) {
    if (to.start < from.start) this.select(from.end, { index: to.start, tail: to.tail });
    else this.select(from.start, { index: Math.max(from.end, to.end), tail: to.tail });
  }

  private pull() {
    const { grip } = this;
    if (!grip) return;
    const { pointer, unit, from } = grip;
    if (!pointer.isDown) this.grip = null;
    const at = pointer.isDown ? { x: pointer.x, y: pointer.y } : { x: pointer.upX, y: pointer.upY };
    const { left, right, top, bottom } = this.editor.input!.hitArea as Phaser.Geom.Rectangle;
    let x = at.x + grip.dx;
    let y = at.y + grip.dy;
    const beyond = this.area ? y - Phaser.Math.Clamp(y, top, bottom) : x - Phaser.Math.Clamp(x, left, right);
    const { now } = this.scene.time;
    if (beyond) {
      if (now - grip.since < TICK) return;
      grip.since = now;
      const most = Phaser.Math.Clamp(beyond, -REACH, REACH);
      if (this.area) y += most - beyond;
      else x += most - beyond;
    } else if (at.x === grip.x && at.y === grip.y) {
      return;
    }
    Object.assign(grip, at);
    const last = this.editor.text.length;
    if (this.area && y + this.top < 0) this.reach(from, { start: 0, end: 0, tail: false });
    else if (this.area && y + this.top - SLACK >= this.editor.linesCount * LINE) this.reach(from, { start: last, end: last, tail: false });
    else this.reach(from, this.spanAt(x, y, unit));
  }

  private press(event: KeyboardEvent) {
    const { key, shiftKey, metaKey } = event;
    if (event.isComposing || event.keyCode === 229 || event.altKey || event.ctrlKey) return;
    if (metaKey && key === "Backspace") return this.wipe(event);
    const start = metaKey ? key === "ArrowLeft" : key === "Home";
    const end = metaKey ? key === "ArrowRight" : key === "End";
    const up = !metaKey && key === "ArrowUp";
    const down = !metaKey && key === "ArrowDown";
    if (!start && !end && !up && !down) return;
    event.preventDefault();
    this.editor.updateEditor();
    this.read();
    const { selectionStart, selectionEnd } = this.editor.textEdit.node!;
    const edge = shiftKey ? this.spot.index : (start || up ? selectionStart : selectionEnd)!;
    const from = edge === this.spot.index ? this.spot : { index: edge, tail: edge === selectionEnd };
    const at = this.rowOf(from);
    const row = this.rows[at];
    if (start || end) {
      this.goal = null;
      return this.move(start ? { index: row.start, tail: false } : { index: row.end, tail: row.soft }, shiftKey);
    }
    const goal = this.goal ?? this.xOf(from, row);
    const next = at + (up ? -1 : 1);
    if (next < 0) this.move({ index: 0, tail: false }, shiftKey);
    else if (next === this.rows.length) this.move({ index: this.chars.length - 1, tail: false }, shiftKey);
    else this.move(this.spotAt(next, goal), shiftKey);
    this.goal = goal;
  }

  private wipe(event: KeyboardEvent) {
    const node = this.editor.textEdit.node!;
    if (node.selectionStart !== node.selectionEnd) return;
    event.preventDefault();
    this.editor.updateEditor();
    this.read();
    const { index } = this.spot;
    node.setSelectionRange(Math.min(this.rows[this.rowOf(this.spot)].start, index), index);
    document.execCommand("delete");
  }

  private follow() {
    if (!this.editor.isOpened) return;
    if (this.read()) this.show();
    this.pull();
    this.settle();
    this.paint();
    this.draw();
  }

  private settle() {
    if (this.area) this.scrollTo(this.top);
    else this.slideTo(-this.editor.textOX);
  }

  private show() {
    this.since = this.scene.time.now;
    this.editor.dirty = true;
    const at = this.rowOf(this.spot);
    if (this.area) return this.scrollTo(Phaser.Math.Clamp(this.top, this.topOf(at + 1 - this.shown), this.topOf(at)));
    const x = this.xOf(this.spot, this.rows[at]);
    this.slideTo(Phaser.Math.Clamp(-this.editor.textOX, x - this.editor.width, x));
  }

  private slideTo(x: number) {
    const least = Math.min(0, this.chars[0].x);
    const left = Phaser.Math.Clamp(x, least, Math.max(least, this.chars[this.chars.length - 1].x - this.editor.width));
    if (this.editor.textOX === -left) return;
    this.editor.textOX = -left;
    this.editor.dirty = true;
  }

  private get shown() {
    return Math.floor(this.editor.height / LINE);
  }

  private topOf(row: number) {
    return row > 0 ? row * LINE + SLACK : 0;
  }

  private scrollTo(y: number) {
    this.top = Phaser.Math.Clamp(y, 0, this.topOf(this.editor.linesCount - this.shown));
    if (this.editor.textOY === -this.top) return;
    this.editor.textOY = -this.top;
    this.editor.dirty = true;
  }

  private paint() {
    const { editor, shade } = this;
    const { selectionStart, selectionEnd } = editor.textEdit.node!;
    const start = selectionStart!;
    const end = selectionEnd!;
    shade.clear();
    if (start === end) return;
    shade.fillStyle(BLUE, GLOW);
    for (let at = this.rowOf({ index: start, tail: false }); at < this.rows.length && this.rows[at].start < end; at += 1) {
      const row = this.rows[at];
      const near = this.xOf({ index: Math.max(start, row.start), tail: false }, row);
      const far = this.xOf({ index: Math.min(end, row.end), tail: false }, row) + (end > row.end && !row.soft ? BREAK : 0);
      const left = Phaser.Math.Clamp(near + editor.textOX, 0, editor.width);
      const right = Phaser.Math.Clamp(far + editor.textOX, 0, editor.width);
      const foot = this.chars[row.start].y + editor.textOY + SLACK;
      const top = Phaser.Math.Clamp(foot - LINE, 0, editor.height);
      const bottom = Phaser.Math.Clamp(foot, 0, editor.height);
      if (right > left && bottom > top) shade.fillRect(Math.round(editor.x + left), Math.round(editor.y + top), Math.round(right - left), Math.round(bottom - top));
    }
  }

  private draw() {
    const { editor, spot } = this;
    const { selectionStart, selectionEnd } = editor.textEdit.node!;
    const row = this.rows[this.rowOf(spot)];
    const top = this.chars[row.start].y + editor.textOY - RISE;
    const from = Math.max(0, top);
    const to = Math.min(editor.height, top + SIZE.body);
    const lit = (this.scene.time.now - this.since) % (BLINK * 2) < BLINK;
    this.setVisible(lit && selectionStart === selectionEnd && to > from);
    this.setPosition(Math.round(editor.x + this.xOf(spot, row) + editor.textOX) - PX, Math.round(editor.y + from)).setSize(PX, to - from);
  }
}
