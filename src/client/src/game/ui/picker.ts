import * as Phaser from "phaser";
import { fromHsv, toHsv } from "../character/dye";
import { openPopup, placeBeside } from "./popup";
import { Skin } from "./skin";

const CELL = 12;
const COLS = 30;
const ROWS = 18;
const HUES = 36;
const BAR = 36;
const PAD = 15;
const W = COLS * CELL + PAD * 2;
const H = ROWS * CELL + BAR + PAD * 3;

const clamp01 = (value: number) => Phaser.Math.Clamp(value, 0, 1);
const tint = (color: string) => parseInt(color.slice(1), 16);

export function openPicker(scene: Phaser.Scene, at: { x: number; y: number; below: number }, color: string, done: (color: string) => void) {
  openPopup(scene, (popup) => {
    const { x, y } = placeBeside(at, at.below, W, H);
    const now = toHsv(color);
    const left = x + PAD;
    const top = y + PAD;
    const strip = top + ROWS * CELL + PAD;
    const board = new Phaser.GameObjects.Graphics(popup);
    const marks = new Phaser.GameObjects.Graphics(popup);
    const frame = new Skin(popup, "field", W, H).setPosition(x, y).setInteractive({ cursor: "crosshair" });
    popup.frame.add([frame, board, marks]);

    const draw = () => {
      board.clear();
      for (let row = 0; row < ROWS; row++) {
        for (let col = 0; col < COLS; col++) {
          board.fillStyle(tint(fromHsv({ hue: now.hue, vivid: col / (COLS - 1), bright: 1 - row / (ROWS - 1) })));
          board.fillRect(left + col * CELL, top + row * CELL, CELL, CELL);
        }
      }
      const wide = (COLS * CELL) / HUES;
      for (let i = 0; i < HUES; i++) board.fillStyle(tint(fromHsv({ hue: (i * 360) / HUES, vivid: 1, bright: 1 }))).fillRect(left + i * wide, strip, wide, BAR);
      const mx = left + Math.round(now.vivid * (COLS - 1)) * CELL;
      const my = top + Math.round((1 - now.bright) * (ROWS - 1)) * CELL;
      const hx = left + now.hue * ((COLS * CELL) / 360);
      marks.clear().lineStyle(3, 0x21151a).strokeRect(mx - 3, my - 3, CELL + 6, CELL + 6).lineStyle(3, 0xfff3cc).strokeRect(mx, my, CELL, CELL);
      marks.lineStyle(3, 0x21151a).strokeRect(hx - 6, strip - 3, 12, BAR + 6).lineStyle(3, 0xfff3cc).strokeRect(hx - 3, strip, 6, BAR);
    };

    let part: "board" | "strip" | null = null;
    const follow = (pointer: Phaser.Input.Pointer) => {
      if (!part || !pointer.isDown) return;
      const across = clamp01((pointer.x - left) / (COLS * CELL));
      if (part === "strip") now.hue = Math.min(359, across * 360);
      else Object.assign(now, { vivid: across, bright: 1 - clamp01((pointer.y - top) / (ROWS * CELL)) });
      draw();
      done(fromHsv(now));
    };
    frame.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      part = pointer.y >= strip - PAD / 2 ? "strip" : "board";
      follow(pointer);
    });
    popup.input.on("pointermove", follow);
    popup.input.on("pointerup", () => (part = null));
    draw();
  });
}
