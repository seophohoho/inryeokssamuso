import * as Phaser from "phaser";
import type CanvasInput from "phaser3-rex-plugins/plugins/canvasinput.js";
import { PX } from "../size";
import { INK, SIZE } from "./theme";

export const LINE = Math.round(SIZE.body * 1.4);
export const SLACK = 6;

const RISE = 22;
const BLINK = 530;

export const plain = (words: string) => words.replaceAll("\f", " ");

type Char = ReturnType<CanvasInput["getCharChildren"]>[number] & { readonly text: string };

interface Row {
  start: number;
  end: number;
  soft: boolean;
}

interface Spot {
  index: number;
  tail: boolean;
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
  private readonly editor: Editor;
  private chars: Char[] = [];
  private rows: Row[] = [];
  private spot: Spot = { index: -1, tail: false };
  private goal: number | null = null;
  private top = 0;
  private since = 0;
  private gripped = -1;

  constructor(
    scene: Phaser.Scene,
    editor: CanvasInput,
    private readonly area: boolean,
  ) {
    super(scene, 0, 0, PX, SIZE.body, Phaser.Display.Color.HexStringToColor(INK).color);
    this.setOrigin(0).setVisible(false);
    this.editor = editor as Editor;
    this.editor.cursorMoveUp = this.editor.cursorMoveDown = () => this.editor;
    this.editor
      .off("pointerdown")
      .off("pointermove")
      .on("pointerdown", (pointer: Phaser.Input.Pointer, x: number, y: number) => {
        const spot = this.under(x, y);
        this.gripped = pointer.downTime;
        this.editor.open();
        this.move(spot, false);
      })
      .on("pointermove", (pointer: Phaser.Input.Pointer, x: number, y: number) => {
        if (this.editor.isOpened && pointer.isDown && pointer.downTime === this.gripped) this.move(this.under(x, y), true);
      })
      .on("cursorout", (char: Char) => this.editor.emit("rangeout", char));
    if (!area) return;
    this.editor
      .on("textchange", () => this.scrollTo(this.top))
      .on("wheel", (pointer: Phaser.Input.Pointer, _dx: number, dy: number, _dz: number, event: Phaser.Types.Input.EventData) => {
        const before = this.top;
        this.scrollTo(before + (dy * (pointer.event as WheelEvent).deltaMode * 32 || dy));
        if (this.top !== before) event.stopPropagation();
      });
  }

  start() {
    this.spot = { index: -1, tail: false };
    const node = this.editor.textEdit.node!;
    node.addEventListener("keydown", (event) => this.press(event as KeyboardEvent));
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
    this.setVisible(false);
  }

  private get focus() {
    const { selectionStart, selectionEnd, selectionDirection } = this.editor.textEdit.node!;
    return (selectionDirection === "backward" ? selectionStart : selectionEnd) ?? 0;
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
      if (x < char.x + char.width / 2) return { index, tail: false };
    }
    return { index: row.end, tail: row.soft };
  }

  private move(spot: Spot, extend: boolean) {
    const node = this.editor.textEdit.node!;
    const { selectionStart, selectionEnd } = node;
    const anchor = !extend ? spot.index : this.focus === selectionStart ? selectionEnd! : selectionStart!;
    node.setSelectionRange(Math.min(anchor, spot.index), Math.max(anchor, spot.index), spot.index < anchor ? "backward" : "forward");
    this.spot = spot;
    this.show();
  }

  private under(x: number, y: number) {
    if (this.editor.isOpened) this.editor.updateEditor();
    this.lay();
    const at = Phaser.Math.Clamp(Math.floor((y + this.top - SLACK) / LINE), 0, this.rows.length - 1);
    this.goal = null;
    return this.spotAt(at, x - this.editor.textOX);
  }

  private press(event: KeyboardEvent) {
    const { key, shiftKey, metaKey } = event;
    if (event.isComposing || event.keyCode === 229 || event.altKey || event.ctrlKey) return;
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

  private follow() {
    if (!this.editor.isOpened) return;
    if (this.read()) this.show();
    if (this.area) this.scrollTo(this.top);
    this.draw();
  }

  private show() {
    this.since = this.scene.time.now;
    this.editor.dirty = true;
    const at = this.rowOf(this.spot);
    if (this.area) {
      const most = at * LINE;
      return this.scrollTo(Phaser.Math.Clamp(this.top, most + LINE + SLACK - this.editor.height, most));
    }
    const x = this.xOf(this.spot, this.rows[at]);
    this.editor.textOX = Phaser.Math.Clamp(this.editor.textOX, -x, this.editor.width - x);
  }

  private scrollTo(y: number) {
    const most = Math.max(0, this.editor.linesCount * LINE + SLACK - this.editor.height);
    this.top = Phaser.Math.Clamp(y, 0, most);
    if (this.editor.textOY === -this.top) return;
    this.editor.textOY = -this.top;
    this.editor.dirty = true;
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
