import * as Phaser from "phaser";
import config from "@shared/config/gacha.json";
import type { GachaDraw } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import type { ClosetFile } from "../character/closet";
import { PX, WIDTH } from "../size";
import { Speaker } from "../sounds";
import { Button } from "../ui/button";
import { icon, text } from "../ui/flow";
import { CREAM, SIZE } from "../ui/theme";
import type { App, WindowScene } from "../ui/window";
import type { DrawCount, Payment, World } from "../world/world";
import { Fanfare, SHOW } from "./fanfare";
import { dyeShelf } from "./shelf";

const COUNTS: DrawCount[] = [1, 10];
const RATES = config.grades.map(({ name, percent }) => `${name} ${percent}%`).join("   ");
const MIDDLE = WIDTH / 2;
const TITLE = 48;
const MACHINE = { x: MIDDLE, y: 90 };
const HOLE = { x: MIDDLE, y: MACHINE.y + 213 * PX };
const BUTTON = { w: 384, h: 78, y: 852, gap: 30 };
const PURSE = { inner: 9, gap: 36 };
const NOTE = 957;
const FADE = 180;

type Strips = Record<string, [string, number][]>;

export class Gacha implements App {
  readonly bare = true;
  private shell!: WindowScene;
  private closet!: ClosetFile;
  private speaker!: Speaker;
  private box!: Phaser.GameObjects.Container;
  private coins: Phaser.GameObjects.Container | null = null;
  private machine: Phaser.GameObjects.Sprite | null = null;
  private skip: Phaser.GameObjects.Text | null = null;
  private fanfare: Fanfare | null = null;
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
    this.speaker = new Speaker(shell, this.world.options);
    this.speaker.load();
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
    this.speaker.stop();
    if (this.unseen.length) this.tell(this.unseen);
    this.unseen = [];
  }

  tap() {
    if (!this.isBusy) return;
    if (this.fanfare) return this.fanfare.tap();
    this.isHurried = true;
    this.speaker.stop("work", "ticket", "drop");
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
    this.draw();
    const machine = this.machine!;
    const feed = payment === "TICKET" ? "ticket" : "work";
    const work = this.until(this.run(machine, `machine_${feed}`));
    this.speaker.stop();
    this.speaker.play(feed);
    machine.chain(`${SHOW}:machine_idle`);
    this.skip = this.hint("화면을 누르면 한 번에 열립니다.");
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
    if (!this.isHurried && !this.isShut) {
      this.speaker.play("drop");
      await this.until(this.run(machine, "machine_drop"));
    }
    if (this.isShut) return;
    this.fanfare = new Fanfare(this.shell, this.box, this.speaker, this.world.look, draws);
    this.shell.tweens.add({ targets: [machine, this.coins, this.skip], alpha: 0, duration: FADE });
    const opened = this.fanfare.play(HOLE);
    if (this.isHurried) this.fanfare.tap();
    await opened;
    this.unseen = [];
    await this.fanfare.leave();
    this.fanfare = null;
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

  private draw() {
    this.shell.paint((box) => {
      this.box = box;
      this.purse();
      this.machine = new Phaser.GameObjects.Sprite(this.shell, MACHINE.x, MACHINE.y, SHOW).setOrigin(0.5, 0).setScale(PX);
      box.add(this.machine.play(`${SHOW}:machine_idle`));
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
    return label;
  }
}
