import * as Phaser from "phaser";
import config from "@shared/config/gacha.json";
import type { GachaDraw } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import type { ClosetFile, Slot } from "../character/closet";
import { wearName } from "../character/names";
import { PX, WIDTH } from "../size";
import { Button } from "../ui/button";
import { clip, icon, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ACCENT, BARK, CREAM, SIZE, SOFT, WINE } from "../ui/theme";
import type { App, WindowScene } from "../ui/window";
import type { DrawCount, Payment, World } from "../world/world";
import { dyeShelf, picturesOf } from "./shelf";

const SHOW = "gacha_show";
const COUNTS: DrawCount[] = [1, 10];
const GRADES = new Map(config.grades.map((each) => [each.grade, each.name]));
const COLORS: Record<string, string> = { COMMON: BARK, RARE: ACCENT, EPIC: "#5c3880", LEGENDARY: WINE };
const RATES = config.grades.map(({ name, percent }) => `${name} ${percent}%`).join("   ");
const MIDDLE = WIDTH / 2;
const TITLE = 48;
const MACHINE = { x: MIDDLE, y: 90 };
const HOLE = { x: MIDDLE, y: MACHINE.y + 213 * PX, scale: 2 };
const BUTTON = { w: 384, h: 78, y: 852, gap: 30 };
const PURSE = { inner: 9, gap: 36 };
const NOTE = 957;
const ONE = { w: 360, h: 366, picture: 192, scale: 6, columns: 1, gap: 0, y: 450 };
const TEN = { w: 246, h: 285, picture: 128, scale: 4, columns: 5, gap: 18, y: 450 };
const PAD = 27;
const FLY = { ms: 330, step: 45 };
const OPEN = { wait: 240, step: 210, crack: 190 };
const POP = { from: 0.6, ms: 180 };

type Size = typeof ONE;
type Spot = { x: number; y: number };
type Strips = Record<string, [string, number][]>;

export class Gacha implements App {
  readonly bare = true;
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private box!: Phaser.GameObjects.Container;
  private coins: Phaser.GameObjects.Container | null = null;
  private machine: Phaser.GameObjects.Sprite | null = null;
  private draws: GachaDraw[] = [];
  private unseen: GachaDraw[] = [];
  private words = "";
  private isReady = false;
  private isBusy = false;
  private isShut = false;
  private isHurried = false;
  private hurry: Promise<void> = Promise.resolve();
  private wake = () => {};

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.closet = closetFile(shell);
    const strips = shell.textures.get(SHOW).customData as { animations: Strips };
    for (const [name, frames] of Object.entries(strips.animations)) {
      const key = `${SHOW}:${name}`;
      if (shell.anims.exists(key)) continue;
      shell.anims.create({ key, frames: frames.map(([frame, duration]) => ({ key: SHOW, frame, duration })), repeat: name.endsWith("_idle") ? -1 : 0 });
    }
    void this.load();
  }

  shut() {
    this.isShut = true;
    if (this.unseen.length) this.tell(this.unseen);
    this.unseen = [];
  }

  tap() {
    if (!this.isBusy) return;
    this.isHurried = true;
    this.wake();
  }

  private async load() {
    this.words = "";
    this.isBusy = true;
    this.draw();
    try {
      await this.refresh();
      this.isReady = true;
    } catch (error) {
      this.words = describeError(error).message;
    }
    this.isBusy = false;
    if (this.isShut) return;
    dyeShelf(this.shell, "hair", this.world.look.hair_color);
    dyeShelf(this.shell, "vehicle", this.world.look.vehicle_color);
    this.draw();
  }

  private refresh() {
    return Promise.all([this.world.load(this.closet), this.world.loadGacha()]);
  }

  private async pull(count: DrawCount, payment: Payment) {
    if (this.isBusy) return;
    this.isBusy = true;
    this.isHurried = false;
    this.hurry = new Promise((done) => (this.wake = done));
    this.words = "";
    this.draws = [];
    this.draw();
    const machine = this.machine!;
    const work = this.until(this.run(machine, "machine_work"));
    machine.chain(`${SHOW}:machine_idle`);
    this.hint("화면을 누르면 건너뜁니다.");
    let draws: GachaDraw[];
    try {
      draws = await this.world.pull(count, payment);
    } catch (error) {
      return this.fail(error);
    }
    if (this.isShut) return this.tell(draws);
    this.unseen = draws;
    this.purse();
    await work;
    if (!this.isHurried && !this.isShut) await this.until(this.run(machine, "machine_drop"));
    if (!this.isHurried && !this.isShut) await this.until(this.reveal(draws));
    if (this.isShut) return;
    this.unseen = [];
    this.draws = draws;
    this.isBusy = false;
    this.draw();
  }

  private async fail(error: unknown) {
    this.words = describeError(error).message;
    if (this.isShut) return void this.world.events.emit("say", this.words);
    if (error instanceof ApiRequestError && error.status < 500) await this.refresh().catch(() => {});
    this.isBusy = false;
    if (!this.isShut) this.draw();
  }

  private tell(draws: GachaDraw[]) {
    const won = draws.filter(({ is_duplicate }) => !is_duplicate).length;
    this.world.events.emit("say", won ? `새 상품 ${won}개를 옷장에 넣었습니다.` : "꽝입니다. 이미 가진 상품이 나왔습니다.");
  }

  private until(job: Promise<unknown>) {
    return Promise.race([job, this.hurry]);
  }

  private run(sprite: Phaser.GameObjects.Sprite, name: string) {
    const done = new Promise<void>((finish) => sprite.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => finish()));
    sprite.play(`${SHOW}:${name}`);
    return done;
  }

  private move(config: Phaser.Types.Tweens.TweenBuilderConfig) {
    return new Promise<void>((done) => this.shell.tweens.add({ ...config, onComplete: () => done() }));
  }

  private wait(ms: number) {
    return new Promise<void>((done) => this.shell.time.delayedCall(ms, done));
  }

  private async reveal(draws: GachaDraw[]) {
    void this.move({ targets: this.machine, alpha: 0, duration: FLY.ms });
    await Promise.all(draws.map((draw, i) => this.unwrap(draw, i, draws.length)));
    await this.wait(OPEN.wait);
  }

  private async unwrap(draw: GachaDraw, i: number, total: number) {
    const { box } = this;
    const size = total === 1 ? ONE : TEN;
    const { x, y } = this.spot(size, i, total);
    const grade = draw.grade.toLowerCase();
    const capsule = this.sprite(HOLE.x, HOLE.y, `capsule_${grade}_idle`, HOLE.scale);
    await this.move({ targets: capsule, x, y, scale: size.scale, delay: i * FLY.step, duration: FLY.ms, ease: "Quad.easeOut" });
    await this.wait(OPEN.wait + i * OPEN.step + (total - 1 - i) * FLY.step);
    if (!capsule.scene) return;
    void this.wait(OPEN.crack).then(() => {
      if (!capsule.scene) return;
      const burst = this.sprite(x, y, `burst_${grade}`, size.scale);
      box.moveBelow<Phaser.GameObjects.GameObject>(burst, capsule);
      burst.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => burst.destroy());
    });
    await this.run(capsule, `capsule_${grade}_open`);
    if (!capsule.scene) return;
    capsule.destroy();
    const card = this.card(draw, size).setPosition(x, y).setScale(POP.from);
    box.add(card);
    await this.move({ targets: card, scale: 1, duration: POP.ms, ease: "Back.easeOut" });
  }

  private sprite(x: number, y: number, name: string, scale: number) {
    const made = new Phaser.GameObjects.Sprite(this.shell, x, y, SHOW).setScale(scale);
    this.box.add(made);
    return made.play(`${SHOW}:${name}`);
  }

  private spot({ w, h, columns, gap, y }: Size, i: number, total: number): Spot {
    const rows = Math.ceil(total / columns);
    const column = i % columns;
    const row = Math.floor(i / columns);
    return { x: MIDDLE + (column - (columns - 1) / 2) * (w + gap), y: y + (row - (rows - 1) / 2) * (h + gap) };
  }

  private draw() {
    this.shell.paint((box) => {
      this.box = box;
      this.machine = null;
      this.purse();
      if (this.draws.length) this.results();
      else this.machine = this.sprite(MACHINE.x, MACHINE.y, "machine_idle", PX).setOrigin(0.5, 0);
      if (!this.isBusy) this.counter();
    });
  }

  private purse() {
    const { shell, world, box } = this;
    this.coins?.destroy();
    const pockets = [["coin", `${world.points}포인트`], ["gacha_ticket", `티켓 ${world.tickets}장`]].map(([name, words]) => ({
      sign: icon(shell, name).setOrigin(0, 0.5),
      amount: text(shell, words, { bold: true, color: CREAM }).setOrigin(0, 0.5),
    }));
    const wide = pockets.reduce((sum, { sign, amount }) => sum + sign.displayWidth + PURSE.inner + amount.width, PURSE.gap * (pockets.length - 1));
    this.coins = new Phaser.GameObjects.Container(shell);
    box.add(this.coins);
    let x = Math.round(MIDDLE - wide / 2);
    for (const { sign, amount } of pockets) {
      this.coins.add([sign.setPosition(x, TITLE), amount.setPosition(x + sign.displayWidth + PURSE.inner, TITLE)]);
      x += sign.displayWidth + PURSE.inner + amount.width + PURSE.gap;
    }
  }

  private results() {
    const { draws, box } = this;
    const size = draws.length === 1 ? ONE : TEN;
    draws.forEach((draw, i) => {
      const { x, y } = this.spot(size, i, draws.length);
      box.add(this.card(draw, size).setPosition(x, y));
    });
  }

  private card({ item_key, grade, is_duplicate }: GachaDraw, { w, h, picture }: Size) {
    const { shell, world } = this;
    const [slot, name] = item_key.split("/") as [Slot, string];
    const card = new Phaser.GameObjects.Container(shell);
    const top = -h / 2;
    card.add(new Skin(shell, "panel", w, h).setPosition(-w / 2, top));
    for (const [atlas, frame] of picturesOf(slot, world.look.body, name)) {
      const image = new Phaser.GameObjects.Image(shell, 0, top + PAD + picture / 2, atlas, frame);
      card.add(image.setScale(picture / image.width).setAlpha(is_duplicate ? 0.4 : 1));
    }
    const lines = [
      text(shell, GRADES.get(grade) ?? grade, { size: SIZE.small, color: COLORS[grade] }),
      clip(text(shell, wearName(slot, name), { bold: true }), w - 30),
      text(shell, is_duplicate ? "꽝! 이미 가진 상품" : "새 상품", { size: SIZE.small, color: is_duplicate ? WINE : SOFT }),
    ];
    let y = top + PAD + picture + 12;
    for (const line of lines) {
      card.add(line.setPosition(-Math.round(line.width / 2), y));
      y += line.height + 3;
    }
    return card;
  }

  private counter() {
    const { shell, world, box } = this;
    if (!this.isReady) {
      const again = new Button(shell, "다시 시도", () => void this.load(), { width: BUTTON.w, height: BUTTON.h });
      box.add(again.setPosition(MIDDLE - BUTTON.w / 2, BUTTON.y));
      return this.hint(this.words);
    }
    const hasTickets = world.tickets > 0 || COUNTS.some((count) => world.isPending(count, "TICKET"));
    const payments: Payment[] = hasTickets ? ["TICKET", "POINT"] : ["POINT"];
    const choices = payments.flatMap((payment) => COUNTS.map((count) => ({ payment, count })));
    const left = MIDDLE - (choices.length * (BUTTON.w + BUTTON.gap) - BUTTON.gap) / 2;
    choices.forEach(({ payment, count }, i) => {
      const isTicket = payment === "TICKET";
      const price = config.draw_price * count;
      const button = new Button(shell, isTicket ? `티켓 ${count}장 뽑기` : `${count}장 뽑기   ${price}포인트`, () => void this.pull(count, payment), {
        look: isTicket || !hasTickets ? "main" : "wood",
        icon: isTicket ? "gacha_ticket" : "coin",
        width: BUTTON.w,
        height: BUTTON.h,
        off: !world.isPending(count, payment) && (isTicket ? count > world.tickets : price > world.points),
      });
      box.add(button.setPosition(left + i * (BUTTON.w + BUTTON.gap), BUTTON.y));
    });
    if (this.words) return this.hint(this.words);
    this.hint(RATES);
    this.hint(`이미 가진 상품이 나오면 꽝입니다. 다음 한 장이 꽝일 확률 ${world.duplicatePercent ?? 0}%`, 36);
    this.hint("같은 등급 안에서는 확률이 모두 같습니다.", 72, SIZE.small);
  }

  private hint(words: string, down = 0, size: number = SIZE.body) {
    const label = text(this.shell, words, { size, color: CREAM, bold: size === SIZE.body });
    this.box.add(label.setPosition(Math.round(MIDDLE - label.width / 2), NOTE + down));
  }
}
