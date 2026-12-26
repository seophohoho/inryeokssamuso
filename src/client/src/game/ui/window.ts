import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { click } from "../sounds";
import { Button } from "./button";
import { closeField } from "./field";
import { Flow, icon, paper, text, type Node } from "./flow";
import { hintOver } from "./hint";
import { dropPhotos } from "./portrait";
import { ScrollArea, type Area } from "./scroll";
import { dropSkins, Skin } from "./skin";
import { onTap } from "./tap";
import { ACCENT, SHADE, SIZE, SOFT, ceil3 } from "./theme";

const W = 1080;
const H = 738;
const TAB = 66;
const X = (WIDTH - W) / 2;
const Y = (HEIGHT - H - TAB) / 2 + TAB;
const EDGE = 12;
const HEAD = 72;
const FOOT = 51;
const FRESH = 5000;
const TIP = 300;
const BACK = 48;
const CORNER = 24;

export const MAIN: Area = { x: X + EDGE, y: Y + EDGE + HEAD, w: W - EDGE * 2, h: H - EDGE * 2 - HEAD - FOOT };
export const PAD = 33;
export const LINE = Y + 36;
export const SHUT = X + W - EDGE - BACK;
export const WIDE = MAIN.w - 18 - PAD * 2;
export const MIDDLE_FOOT = Y + H - 90;
export const MIDDLE_BODY = MIDDLE_FOOT - 12 - MAIN.y;

export interface Tabs {
  items: { key: string; title: string; icon: string }[];
  at: string;
  pick: (key: string) => void;
}

export interface Page {
  title: string;
  calm: string;
  tabs?: Tabs;
  corner?: (scene: Phaser.Scene) => Node;
  back?: () => void;
  head?: (flow: Flow) => void;
  foot?: (scene: Phaser.Scene) => Node[];
  centered?: boolean;
  fixed?: (box: Phaser.GameObjects.Container) => Area;
  body: (flow: Flow) => void;
}

export interface App {
  locked?: boolean;
  bare?: boolean;
  tap?(): void;
  open(shell: WindowScene): void;
  shut?(): void;
}

export class WindowScene extends Phaser.Scene {
  isOpen = false;
  private app!: App;
  private frame!: Phaser.GameObjects.Container;
  private fixed!: Phaser.GameObjects.Container;
  private over!: Phaser.GameObjects.Container;
  private scroll!: ScrollArea;
  private title!: Phaser.GameObjects.Text;
  private note!: Phaser.GameObjects.Text;
  private calm = "";
  private fill = () => {};
  private quiet?: Phaser.Time.TimerEvent;

  constructor() {
    super("window");
  }

  start(from: Phaser.Scene, app: App) {
    if (this.isOpen) return;
    this.isOpen = true;
    this.app = app;
    from.scene.launch("window");
  }

  create() {
    if (!this.isOpen) return;
    this.frame = this.add.container();
    const { locked, bare } = this.app;
    const cover = new Phaser.GameObjects.Rectangle(this, 0, 0, WIDTH, HEIGHT, SHADE, locked ? 0 : bare ? 0.85 : 0.5).setOrigin(0).setInteractive();
    if (bare) cover.on("pointerdown", () => this.app.tap?.());
    else if (!locked) cover.on("pointerdown", () => this.dismiss());
    const body = new Skin(this, "window", W, H).setPosition(X, Y).setInteractive({ cursor: "default" }).setVisible(!bare);
    this.title = text(this, "", { size: SIZE.title, bold: true }).setOrigin(0, 0.5).setPosition(MAIN.x + PAD, LINE);
    this.note = text(this, "", { size: SIZE.small, color: SOFT }).setPosition(MAIN.x + PAD, MAIN.y + MAIN.h + 12);
    this.fixed = new Phaser.GameObjects.Container(this);
    this.frame.add([cover, body, this.title, this.note, this.fixed]);
    if (!locked) this.frame.add(new Button(this, "", () => this.close(), { icon: "close", width: BACK, height: BACK }).setPosition(bare ? WIDTH - CORNER - BACK : SHUT, bare ? CORNER : LINE - BACK / 2));
    this.scroll = new ScrollArea(this, this.frame, MAIN);
    this.over = this.add.container();
    this.cameras.main.ignore(this.over);
    this.scroll.camera.ignore(this.over);
    this.cameras.add(0, 0, WIDTH, HEIGHT).ignore([this.frame, this.scroll.box]);
    this.input.setPollRate(100);
    this.input.on("wheel", () => this.tip(null));
    this.scene.bringToTop();
    this.events.once("shutdown", () => {
      dropSkins(this);
      dropPhotos(this);
    });
    for (const camera of this.cameras.cameras) camera.setAlpha(0);
    this.tweens.add({ targets: [...this.cameras.cameras], alpha: 1, duration: 120 });
    this.app.open(this);
  }

  paint(fill: (box: Phaser.GameObjects.Container) => void) {
    this.tip(null);
    this.fixed.removeAll(true);
    fill(this.fixed);
  }

  show(page: Page, at = 0) {
    closeField();
    this.tip(null);
    this.fixed.removeAll(true);
    this.scroll.box.removeAll(true);
    this.title.setText(page.title).setX(MAIN.x + PAD + (page.back ? BACK + 15 : 0));
    this.calm = page.calm;
    this.hush();
    if (page.tabs) this.drawTabs(page.tabs);
    if (page.corner) {
      const badge = page.corner(this);
      this.fixed.add(badge.setPosition(X + W - badge.displayWidth, Y - badge.displayHeight - EDGE));
    }
    if (page.back) this.fixed.add(new Button(this, "", page.back, { icon: "back", width: BACK, height: BACK }).setPosition(MAIN.x + PAD, LINE - BACK / 2));
    if (page.foot) this.drawFoot(page.foot(this), page.centered);
    const top = page.head ? this.drawHead(page.head) : MAIN.y;
    const area = page.fixed?.(this.fixed) ?? { ...MAIN, y: top, h: (page.centered ? MIDDLE_FOOT - 12 : MAIN.y + MAIN.h) - top };
    this.scroll.place(area);
    const inner = page.fixed ? { x: 0, y: 0, w: area.w - 18 } : { x: PAD, y: 6, w: area.w - 18 - PAD * 2 };
    this.fill = () => {
      const flow = new Flow(this, this.scroll.box, inner.x, inner.y, inner.w);
      page.body(flow);
      this.scroll.setTall(flow.y + 12);
    };
    this.fill();
    this.scroll.scrollTo(at);
  }

  redraw(at = Infinity) {
    this.tip(null);
    this.scroll.box.removeAll(true);
    this.fill();
    this.scroll.scrollTo(at);
  }

  get at() {
    return this.scroll.at;
  }

  set at(y: number) {
    this.scroll.scrollTo(y);
  }

  readonly place = (node: Phaser.GameObjects.Components.Transform & { parentContainer: Phaser.GameObjects.Container }) => {
    let top = node.parentContainer;
    while (top?.parentContainer) top = top.parentContainer;
    if (top === this.scroll.box) return this.scroll.toScreen(node);
    const { tx, ty } = node.getWorldTransformMatrix();
    return { x: tx, y: ty };
  };

  tip(target: Phaser.GameObjects.Image | null, fill?: (flow: Flow) => void) {
    this.over.removeAll(true);
    if (!target || !fill) return;
    const { box } = paper(this, "tip", TIP, 21, fill);
    const { x, y } = this.place(target);
    const left = Math.min(x + target.displayWidth * 0.7, WIDTH - TIP - EDGE);
    const top = Math.min(y + target.displayHeight * 0.7, HEIGHT - box.height - EDGE);
    this.over.add(box.setPosition(Math.round(left), Math.round(top)));
  }

  say(words: string) {
    if (!this.isOpen || !this.note?.scene) return;
    this.quiet?.remove();
    this.note.setText(words).setColor(ACCENT).setFontStyle("bold");
    this.quiet = this.time.delayedCall(FRESH, () => this.hush());
  }

  dismiss() {
    if (!this.isOpen) return;
    click(this);
    this.close();
  }

  close() {
    if (!this.isOpen) return;
    closeField();
    this.isOpen = false;
    this.app.shut?.();
    this.scene.stop();
  }

  private hush() {
    this.quiet?.remove();
    this.note.setText(this.calm).setColor(SOFT).setFontStyle("normal");
  }

  private drawHead(head: (flow: Flow) => void) {
    const flow = new Flow(this, this.fixed, MAIN.x + PAD, MAIN.y + 6, WIDE);
    head(flow);
    return flow.y + 12;
  }

  private drawFoot(nodes: Node[], centered = false) {
    const total = nodes.reduce((sum, node) => sum + node.displayWidth + 6, -6);
    let x = centered ? Math.round((WIDTH + total) / 2) : MAIN.x + PAD + WIDE;
    for (const node of nodes.reverse()) {
      x -= node.displayWidth;
      this.fixed.add(node.setPosition(x, centered ? MIDDLE_FOOT : MAIN.y + MAIN.h + 6));
      x -= 6;
    }
  }

  private drawTabs({ items, at, pick }: Tabs) {
    let x = X + 24;
    for (const { key, title, icon: name } of items) {
      const on = key === at;
      const sign = icon(this, name);
      const wide = ceil3(sign.displayWidth + 24);
      const skin = new Skin(this, on ? "tab_on" : "tab", wide, on ? TAB + EDGE : TAB).setPosition(x, Y - TAB);
      sign.setPosition(Math.round(x + (wide - sign.displayWidth) / 2), Math.round(Y - TAB + 6 + (TAB - 6 - sign.displayHeight) / 2));
      this.fixed.add([skin, sign]);
      hintOver(skin, this.fixed, title);
      if (on) {
        skin.setInteractive({ cursor: "default" });
      } else {
        onTap(skin, () => pick(key));
        skin.on("pointerover", () => skin.dress("tab_hover"));
        skin.on("pointerout", () => skin.dress("tab"));
      }
      x += wide + 6;
    }
  }
}
