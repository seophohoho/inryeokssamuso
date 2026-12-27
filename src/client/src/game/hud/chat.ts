import * as Phaser from "phaser";
import { realtime } from "../realtime";
import type { ChatMessage } from "@shared/types/contracts";
import { chatHistory } from "../data/server";
import { HEIGHT, PX } from "../size";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { text } from "../ui/flow";
import { ScrollArea } from "../ui/scroll";
import { IVORY, OAK, RIM, SEAM, SIZE, TRACK } from "../ui/theme";
import { Feed } from "./feed";
import { saying } from "./saying";

const X = 24;
const W = 570;
const HEAD = 45;
const LOG = 216;
const FOOT = 57;
const EDGE = 6;
const PAD = 15;
const BAR = FOOT + EDGE * 2;
const TALL = HEAD + LOG + BAR;
const BOTTOM = HEIGHT - 24;
const FLOOR = BOTTOM - EDGE - FOOT;
const WRAP = W - PAD * 2 - 24;
const SEND = 96;
const KEPT = 100;
const RECENT = 4;
const ROLL = 9;
const CLOCK = new Intl.DateTimeFormat("en-US", { timeZone: "Asia/Seoul", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });

export const CHAT_AREA = { x: X, y: BOTTOM - TALL, wide: W, tall: TALL };

export interface ChatLine {
  who: string;
  words: string;
  mine: boolean;
  at?: string;
}

export class Chat {
  isOpen = false;
  private readonly field: Field;
  private readonly panel: Phaser.GameObjects.Container;
  private readonly back: Phaser.GameObjects.Rectangle;
  private readonly rim: Phaser.GameObjects.Graphics;
  private readonly title: Phaser.GameObjects.Text;
  private readonly log: ScrollArea;
  private readonly feed: Feed;
  private readonly unsure = new Map<string, string>();
  private messages: ChatMessage[] = [];
  private turn = 0;
  private lines: Phaser.GameObjects.Container[] = [];
  private blank: Phaser.GameObjects.Container | null = null;
  private motion: Phaser.Tweens.Tween | null = null;
  private part = 0;
  private channel = 0;

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
    private readonly me: string,
    private readonly said: (words: string) => string,
    private readonly opened: () => void,
    private readonly failed: () => void,
  ) {
    this.feed = new Feed(scene, frame, X, BOTTOM - BAR, W);
    this.back = new Phaser.GameObjects.Rectangle(scene, X, BOTTOM - TALL, W, TALL, IVORY).setOrigin(0).setInteractive({ cursor: "default" });
    this.rim = new Phaser.GameObjects.Graphics(scene);
    this.title = text(scene, "", { size: SIZE.small, bold: true });
    this.field = new Field(scene, {
      width: W - EDGE * 2 - SEND,
      max: realtime.chat_max_length,
      onEnter: () => (this.post() ? this.field.open() : this.close()),
      onOpen: () => this.open(),
      onDone: () => this.left(),
    });
    const send = () => {
      this.post();
      this.field.open();
    };
    const button = new Button(scene, "보내기", send, { width: SEND, height: FOOT, size: SIZE.small });
    this.panel = new Phaser.GameObjects.Container(scene, 0, 0, [
      this.back,
      this.rim,
      this.title,
      this.field.setPosition(X + EDGE, FLOOR),
      button.setPosition(X + W - EDGE - SEND, FLOOR),
    ]);
    frame.add(this.panel);
    this.log = new ScrollArea(scene, this.panel, { x: X + EDGE, y: FLOOR - LOG, w: W - EDGE * 2, h: LOG }, TRACK);
    this.unfold(0);

    scene.input.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      if (!this.holds(pointer)) this.close();
    });
    const resume = () => {
      if (this.isOpen && !this.field.isOpen) this.field.open();
    };
    scene.input.on("pointerup", resume).on("pointerupoutside", resume);
  }

  open() {
    if (!this.isOpen) {
      this.isOpen = true;
      this.opened();
      this.feed.setShown(false);
      this.roll();
      this.slide(1);
    }
    this.field.open();
  }

  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    this.field.close();
    this.slide(0);
  }

  invite(key: string) {
    this.field.setHint(`채팅하려면 ${key} 키를 눌러 주세요`);
  }

  enter(channel: number) {
    if (channel !== this.channel) {
      this.channel = channel;
      this.title.setText(`채팅 · ${channel}채널`);
      this.messages = [];
      this.unsure.clear();
      this.feed.clear();
      this.fill();
    }
    void this.load();
  }

  giveBack(id: string) {
    const words = this.unsure.get(id);
    if (!words) return;
    this.unsure.delete(id);
    this.field.giveBack(words);
  }

  hear(message: ChatMessage) {
    if (message.sender.user_id === this.me) {
      const heard = [...this.unsure].find(([, words]) => words === message.content);
      if (heard) this.unsure.delete(heard[0]);
    }
    if (message.channel_no === this.channel) this.merge([message]);
  }

  private async load() {
    const turn = ++this.turn;
    try {
      const found = await chatHistory(this.channel);
      if (turn === this.turn) this.merge(found);
    } catch {
      if (turn === this.turn) this.failed();
    }
  }

  private merge(found: ChatMessage[]) {
    const known = new Set(this.messages.map(({ id }) => id));
    const fresh = found.filter(({ id }) => !known.has(id)).sort((a, b) => Date.parse(a.sent_at) - Date.parse(b.sent_at));
    if (!fresh.length) return;
    const last = this.messages.at(-1);
    const after = !!last && Date.parse(fresh[0].sent_at) >= Date.parse(last.sent_at);
    this.messages = [...this.messages, ...fresh].sort((a, b) => Date.parse(a.sent_at) - Date.parse(b.sent_at)).slice(-KEPT);
    if (after) for (const message of fresh) this.put(this.dated(message));
    else this.fill();
    fresh.slice(-RECENT).forEach((message, i) => this.feed.put(this.line(message), i * 500));
  }

  private line({ sender, content }: ChatMessage): ChatLine {
    return { who: sender.nickname, words: content, mine: sender.user_id === this.me };
  }

  private dated(message: ChatMessage): ChatLine {
    return { ...this.line(message), at: CLOCK.format(new Date(message.sent_at)).replace(",", "") };
  }

  private fill() {
    this.scene.tweens.killTweensOf(this.lines);
    this.log.box.removeAll(true);
    this.lines = [];
    this.blank = null;
    for (const message of this.messages) this.put(this.dated(message));
    if (!this.messages.length) this.blank = this.put({ who: "", words: "아직 나눈 이야기가 없습니다.", mine: false });
  }

  private holds({ x, y }: Phaser.Input.Pointer) {
    return x >= X && x < X + W && y >= BOTTOM - TALL && y < BOTTOM;
  }

  private left() {
    const { activePointer } = this.scene.input;
    if (!activePointer.isDown || !this.holds(activePointer)) this.close();
  }

  private slide(to: 0 | 1) {
    this.motion?.stop();
    this.motion = this.scene.tweens.addCounter({
      from: this.part,
      to,
      duration: to ? 260 : 160,
      ease: to ? "Cubic.easeOut" : "Cubic.easeIn",
      onUpdate: (tween) => this.unfold(tween.getValue() ?? to),
      onComplete: () => {
        this.unfold(to);
        if (!to) this.feed.setShown(true);
      },
    });
  }

  private unfold(part: number) {
    this.part = part;
    const tall = Math.round(BAR + (TALL - BAR) * part);
    const top = BOTTOM - tall;
    const roof = Math.round(top + EDGE + HEAD * part);
    const clear = Phaser.Math.Clamp(part * 3 - 2, 0, 1);
    this.back.setPosition(X, top).setSize(W, tall);
    this.rim
      .clear()
      .fillStyle(OAK)
      .fillRect(X + EDGE, top + EDGE, W - EDGE * 2, roof - top - EDGE)
      .fillStyle(SEAM)
      .fillRect(X + EDGE, Math.max(top + EDGE, roof - PX), W - EDGE * 2, Math.min(PX, roof - top - EDGE))
      .lineStyle(PX, OAK)
      .strokeRect(X + PX * 1.5, top + PX * 1.5, W - PX * 3, tall - PX * 3)
      .lineStyle(PX, RIM)
      .strokeRect(X + PX / 2, top + PX / 2, W - PX, tall - PX);
    this.title.setPosition(X + PAD, top + 12).setAlpha(clear);
    this.log.setShown(FLOOR > roof, part === 1);
    this.log.place({ x: X + EDGE, y: roof, w: W - EDGE * 2, h: FLOOR - roof });
    this.log.scrollTo(Infinity);
  }

  private post() {
    const words = this.field.value.trim();
    if (!words) return false;
    this.unsure.set(this.said(words), words);
    this.field.setValue("");
    return true;
  }

  private put(words: ChatLine) {
    if (this.blank) {
      this.blank.destroy();
      this.lines = this.lines.filter((each) => each !== this.blank);
      this.blank = null;
    }
    const line = saying(this.scene, words, WRAP);
    this.lines.push(line);
    this.log.box.add(line);
    if (this.lines.length > KEPT) this.lines.shift()!.destroy();
    this.lay();
    return line;
  }

  private lay() {
    this.scene.tweens.killTweensOf(this.lines);
    const all = this.lines.reduce((sum, { height }) => sum + height + 3, 0);
    let y = Math.max(6, LOG - all - 6);
    for (const line of this.lines) {
      line.setPosition(PAD, y).setAlpha(1);
      y += line.height + 3;
    }
    this.log.setTall(y + 6);
    this.log.scrollTo(Infinity);
  }

  private roll() {
    this.lay();
    this.lines
      .slice(-ROLL)
      .reverse()
      .forEach((line, i) => {
        const { y } = line;
        line.setAlpha(0).setY(y + 24);
        this.scene.tweens.add({ targets: line, y, alpha: 1, delay: 30 + i * 35, duration: 180, ease: "Cubic.easeOut" });
      });
  }
}
