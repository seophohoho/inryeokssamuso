import * as Phaser from "phaser";
import { EDGE, fontOf, INK, SIZE, SOFT, ceil3 } from "./theme";
import { PX } from "../size";
import { Button } from "./button";
import { Skin } from "./skin";

const STROKE = 4;

export type Node = Phaser.GameObjects.GameObject &
  Phaser.GameObjects.Components.Transform & { displayWidth: number; displayHeight: number };

export interface TextLook {
  size?: number;
  color?: string;
  bold?: boolean;
  width?: number;
  align?: "left" | "center" | "right";
  spacing?: number;
  lines?: number;
}

export function text(scene: Phaser.Scene, words: string, { size = SIZE.body, color = INK, bold = false, width, align = "left", spacing, lines = 0 }: TextLook = {}) {
  const made = new Phaser.GameObjects.Text(scene, 0, 0, words, {
    fontFamily: fontOf(size, bold),
    fontSize: size,
    color,
    align,
    testString: "|MÉqgy힣뭘",
    padding: { top: 2, bottom: 2 },
    maxLines: lines,
    lineSpacing: spacing ?? 6,
    ...(width ? { wordWrap: { width, useAdvancedWrap: true } } : {}),
  });
  if (width && align !== "left") made.setFixedSize(width, 0);
  return made;
}

export function outline(made: Phaser.GameObjects.Text, color: string = EDGE) {
  const { style } = made;
  const sync = style.syncStyle.bind(style);
  style.syncStyle = (canvas, context) => {
    sync(canvas, context);
    context.lineJoin = "miter";
  };
  return made.setStroke(color, STROKE);
}

export function clip(made: Phaser.GameObjects.Text, width: number) {
  if (made.width <= width) return made;
  let words = made.text;
  while (words && made.width > width) {
    words = words.slice(0, -1);
    made.setText(words.trimEnd() + "…");
  }
  return made;
}

export function icon(scene: Phaser.Scene, name: string, scale = PX) {
  return new Phaser.GameObjects.Image(scene, 0, 0, "ui", name).setOrigin(0).setScale(scale);
}

export class Flow {
  constructor(
    readonly scene: Phaser.Scene,
    readonly box: Phaser.GameObjects.Container,
    readonly x: number,
    public y: number,
    readonly width: number,
  ) {}

  put<T extends Node>(node: T, gap = 0) {
    node.setPosition(this.x, Math.round(this.y + gap));
    this.box.add(node);
    this.y = node.y + node.displayHeight;
    return node;
  }

  middle<T extends Node>(node: T, gap = 0) {
    this.put(node, gap);
    node.x = Math.round(this.x + (this.width - node.displayWidth) / 2);
    return node;
  }

  right<T extends Node>(node: T, gap = 0) {
    this.put(node, gap);
    node.x = Math.round(this.x + this.width - node.displayWidth);
    return node;
  }

  text(words: string, look: TextLook = {}, gap = 0) {
    return this.put(text(this.scene, words, { width: this.width, ...look }), gap);
  }

  row(nodes: Node[], { gap = 0, space = 12, line = 12, align = "left" }: { gap?: number; space?: number; line?: number; align?: "left" | "center" } = {}) {
    const rows: Node[][] = [];
    let used = 0;
    for (const node of nodes) {
      if (!rows.length || used + node.displayWidth > this.width) {
        rows.push([]);
        used = 0;
      }
      rows[rows.length - 1].push(node);
      used += node.displayWidth + space;
    }
    let y = Math.round(this.y + gap);
    for (const row of rows) {
      const tall = Math.max(...row.map((node) => node.displayHeight));
      const wide = row.reduce((sum, node) => sum + node.displayWidth + space, -space);
      let x = this.x + (align === "center" ? Math.round((this.width - wide) / 2) : 0);
      for (const node of row) {
        node.setPosition(x, y + Math.round((tall - node.displayHeight) / 2));
        this.box.add(node);
        x += Math.ceil(node.displayWidth) + space;
      }
      y += tall + line;
    }
    if (rows.length) this.y = y - line;
  }

  pair(name: string, value: string | Node, { label = 144, size = SIZE.body, gap = 12, line = 0 }: { label?: number; size?: number; gap?: number; line?: number } = {}) {
    const top = Math.round(this.y + gap);
    const title = text(this.scene, name, { size, color: SOFT });
    title.setPosition(this.x, top + Math.max(0, Math.round((line - title.height) / 2)));
    const body = typeof value === "string" ? text(this.scene, value, { size, width: this.width - label }) : value;
    body.setPosition(this.x + label, top);
    this.box.add([title, body]);
    this.y = top + Math.max(title.height, body.displayHeight);
  }

  lead(face: Node, title: Phaser.GameObjects.Text, space: number) {
    const top = Math.round(this.y);
    const tall = Math.max(face.displayHeight, title.height);
    face.setPosition(this.x, top + Math.round((tall - face.displayHeight) / 2));
    title.setPosition(this.x + face.displayWidth + space, top + Math.round((tall - title.height) / 2));
    this.box.add([face, title]);
    this.y = top + tall;
  }

  column(x: number, width: number, gap = 0) {
    return new Flow(this.scene, this.box, this.x + x, this.y + gap, width);
  }
}

export function group(scene: Phaser.Scene, width: number, fill: (flow: Flow) => void) {
  const box = new Phaser.GameObjects.Container(scene);
  const flow = new Flow(scene, box, 0, 0, width);
  fill(flow);
  return box.setSize(width, flow.y);
}

export function paper(scene: Phaser.Scene, look: string, width: number, pad: number, fill: (flow: Flow) => void) {
  const box = new Phaser.GameObjects.Container(scene);
  const flow = new Flow(scene, box, pad, pad, width - pad * 2);
  fill(flow);
  const height = ceil3(flow.y + pad);
  const skin = new Skin(scene, look, width, height);
  box.addAt(skin, 0).setSize(width, height);
  return { box, skin };
}

export function trouble(flow: Flow, message: string, label: string, done: () => void) {
  const { scene } = flow;
  const note = paper(scene, "card", 600, 45, (inner) => {
    inner.put(text(scene, message, { width: inner.width, align: "center" }));
    inner.middle(new Button(scene, label, done), 24);
  });
  flow.middle(note.box, 60);
}

export const waiting = (flow: Flow) => void flow.middle(text(flow.scene, "불러오는 중입니다."), 240);
