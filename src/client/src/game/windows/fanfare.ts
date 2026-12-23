import * as Phaser from "phaser";
import catalog from "@shared/config/items.json";
import config from "@shared/config/gacha.json";
import type { GachaDraw } from "@shared/types/contracts";
import type { Slot } from "../character/closet";
import type { Look } from "../character/look";
import { wearName } from "../character/names";
import { HEIGHT, PX, WIDTH } from "../size";
import type { SoundName, Speaker } from "../sounds";
import { clip, outline, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { ACCENT, BARK, ceil3, CREAM, FADED, SIZE, SOFT, WINE } from "../ui/theme";
import type { WindowScene } from "../ui/window";
import { picturesOf } from "./shelf";

export const SHOW = "gacha_show";

const MIDDLE = WIDTH / 2;
const RANKS = config.grades.map(({ grade }) => grade as string);
const GRADES = new Map(config.grades.map((each) => [each.grade as string, each.name]));
const COLORS: Record<string, string> = { COMMON: BARK, RARE: ACCENT, EPIC: "#5c3880", LEGENDARY: WINE };
const FRAME = { top: 36, bottom: 1044, head: 72, rim: 15 };
const INSIDE = { top: FRAME.top + FRAME.head, bottom: FRAME.bottom - FRAME.rim };
const GROUND = 972;
const POD = { x: MIDDLE, y: 864, mouth: 852, lift: 36 };
const TITLE = FRAME.top + 36;
const NOTE = 1002;
const ENTER = { ms: 330, from: 0.3 };
const SHAKE = { at: 390, step: 60, far: 9 };
const FIREWORKS = [[-0.28, 330, 420], [0.3, 270, 690], [0, 390, 960]] as const;
const TINTS = [0xf2f4f0, 0xecbaae, 0xbacbd4, 0xffd67a];
const FAN = { grow: 330, sweep: 480 };
const REEL = { gap: 114, speed: 480, near: 1.2, far: 3, full: 390, margin: 42 };
const RIBBON = { lap: 3200, spin: 0.0165, trail: 560, narrow: 66, thick: 15, tilt: 0.3 };
const GLOW = { ms: 3600, cool: 540, alpha: 0.92 };
const RAIN = 1500;
const LAND = { step: 230, last: 420 };
const SCALE = [0, 200, 400, 500, 700, 900, 1000, 1200, 1400];
const TAG = { pad: 15, tall: 12, gap: 9, up: 12 };
const GUARD = 500;
const LEAVE = 150;
const LONGEST = 50;
const SKY = [[0x14213d, 0x68b6ff], [0x1a2949, 0x7ac1ff], [0x1e3054, 0x8accff], [0x263b66, 0x9cd6ff]];
const FAR = [0x22345c, 0x96bee6];
const NEAR = [0x18243f, 0x6b8fb8];
const PANE = [0xffd166, 0xdff2ff];
const PAVE = [0x2c3e5a, 0xa8c7e3];
const CURB = [0x1f3054, 0x7d9ec0];
const BLUE = 0x2333d2;
const RED = 0xc02840;
const ORANGE = 0xd2692f;
const YELLOW = 0xd8cf33;

interface Beam {
  angle: number;
  half: number;
  color: number;
  late?: boolean;
}

interface Plan {
  wide: number;
  open: number;
  spin: number;
  late: number;
  beams: Beam[];
  stops: [number, number][];
  medal: number;
  name: number;
  loop: number;
  ribbons: number;
  song: SoundName;
  title: string;
}

interface Line extends Beam {
  from: number;
  shut: boolean;
  goods: { image: Phaser.GameObjects.Image; far: number }[];
}

interface Spot {
  x: number;
  y: number;
}

interface Tower {
  x: number;
  wide: number;
  tall: number;
  isNear: boolean;
  panes: Spot[];
}

const ONE: Plan = {
  wide: 690,
  open: 780,
  spin: 6000,
  late: 0,
  beams: [{ angle: 0, half: 60, color: BLUE }],
  stops: [[0, 420]],
  medal: 4,
  name: 570,
  loop: 318,
  ribbons: 2,
  song: "spin_1",
  title: "캡슐 발견!",
};
const TEN: Plan = {
  wide: 1290,
  open: 1500,
  spin: 8800,
  late: 4600,
  beams: [
    { angle: 30, half: 54, color: ORANGE },
    { angle: -30, half: 54, color: ORANGE },
    { angle: 0, half: 57, color: RED },
    { angle: 60, half: 54, color: YELLOW, late: true },
    { angle: -60, half: 54, color: YELLOW, late: true },
  ],
  stops: [[-60, 330], [60, 330], [-60, 600], [60, 600], [-30, 430], [30, 430], [-30, 690], [30, 690], [0, 300], [0, 570]],
  medal: 3,
  name: 186,
  loop: 600,
  ribbons: 4,
  song: "spin_10",
  title: "캡슐 10개 발견!",
};

const snap = (value: number) => Math.round(value / PX) * PX;
const rad = Phaser.Math.DegToRad;
const lerp = Phaser.Math.Linear;
const toned = Phaser.Display.Color.ValueToColor;
const ease = (value: number) => Phaser.Math.Easing.Cubic.Out(Phaser.Math.Clamp(value, 0, 1));
const rankOf = ({ grade, is_duplicate }: GachaDraw) => RANKS.indexOf(grade) - (is_duplicate ? RANKS.length : 0);

export class Fanfare {
  private readonly plan: Plan;
  private readonly stage: Phaser.GameObjects.Container;
  private readonly lines: Line[];
  private readonly cues: [number, () => void][] = [];
  private readonly goods: [string, string][];
  private readonly city: Tower[];
  private readonly order: number[];
  private readonly landed = new Set<number>();
  private readonly glow: Phaser.GameObjects.Rectangle;
  private readonly sky: Phaser.GameObjects.Container;
  private readonly scene: Phaser.GameObjects.Graphics;
  private readonly light: Phaser.GameObjects.Graphics;
  private readonly reel: Phaser.GameObjects.Container;
  private readonly ribbon: Phaser.GameObjects.Graphics;
  private readonly front: Phaser.GameObjects.Container;
  private readonly pod: Phaser.GameObjects.Container;
  private readonly medals: Phaser.GameObjects.Container;
  private readonly tags: Phaser.GameObjects.Container;
  private readonly title: Phaser.GameObjects.Text;
  private readonly note: Phaser.GameObjects.Text;
  private readonly opened: Promise<void>;
  private readonly closed: Promise<void>;
  private fountain: Phaser.GameObjects.Particles.ParticleEmitter | null = null;
  private rain: Phaser.GameObjects.Particles.ParticleEmitter | null = null;
  private now = 0;
  private heat = 0;
  private dawn = 0;
  private openedAt = Infinity;
  private isUnsealed = false;
  private isTied = false;
  private open = () => {};
  private close = () => {};

  constructor(
    private readonly shell: WindowScene,
    box: Phaser.GameObjects.Container,
    private readonly speaker: Speaker,
    private readonly look: Look,
    private readonly draws: GachaDraw[],
  ) {
    this.plan = draws.length === 1 ? ONE : TEN;
    this.lines = this.plan.beams.map((beam) => ({ ...beam, from: Infinity, shut: false, goods: [] }));
    this.goods = this.pool();
    this.city = this.build();
    this.order = draws.map((_, i) => i).sort((a, b) => rankOf(draws[a]) - rankOf(draws[b]));
    this.opened = new Promise((done) => (this.open = done));
    this.closed = new Promise((done) => (this.close = done));
    const { wide, title } = this.plan;
    this.glow = new Phaser.GameObjects.Rectangle(shell, 0, 0, WIDTH, HEIGHT, 0xfff3ae).setOrigin(0).setAlpha(0);
    this.sky = new Phaser.GameObjects.Container(shell).setAlpha(0);
    const frame = new Skin(shell, "window", wide, FRAME.bottom - FRAME.top).setPosition(MIDDLE - wide / 2, FRAME.top);
    this.scene = new Phaser.GameObjects.Graphics(shell);
    this.light = new Phaser.GameObjects.Graphics(shell).setAlpha(0.86);
    this.reel = new Phaser.GameObjects.Container(shell);
    this.ribbon = new Phaser.GameObjects.Graphics(shell);
    this.front = new Phaser.GameObjects.Container(shell);
    this.pod = new Phaser.GameObjects.Container(shell);
    this.medals = new Phaser.GameObjects.Container(shell);
    this.tags = new Phaser.GameObjects.Container(shell);
    this.title = text(shell, "", { size: SIZE.title, bold: true });
    this.note = outline(text(shell, "", { color: CREAM, bold: true }));
    this.write(this.title, title, TITLE);
    this.write(this.note, "화면을 누르면 한 번에 열립니다.", NOTE);
    this.stage = new Phaser.GameObjects.Container(shell, 0, 0, [this.glow, this.sky, frame, this.scene, this.light, this.reel, this.pod, this.front, this.ribbon, this.medals, this.tags, this.title, this.note]);
    box.add(this.stage);
    for (let i = 0; i < 7; i++) this.sky.add(new Phaser.GameObjects.Image(shell, Math.random() * WIDTH, Math.random() * HEIGHT, SHOW, "blob").setScale(3 + (i % 4)).setAlpha(0.7));
    this.paint();
    const tick = (_: number, delta: number) => this.tick(Math.min(delta, LONGEST));
    shell.events.on(Phaser.Scenes.Events.UPDATE, tick);
    this.stage.once(Phaser.GameObjects.Events.DESTROY, () => shell.events.off(Phaser.Scenes.Events.UPDATE, tick));
  }

  play(from: Spot) {
    const { open, spin, late, song } = this.plan;
    this.speaker.play("pod");
    this.stage.setAlpha(0);
    this.tween(this.stage, { alpha: 1, duration: 150 });
    const whole = this.image(`pod_${this.grade}`, 0, 0);
    this.pod.add(whole).setPosition(from.x, from.y).setScale(ENTER.from);
    this.tween(this.pod, { x: POD.x, y: POD.y, scale: 1, duration: ENTER.ms, ease: "Back.easeOut" });
    for (let at = SHAKE.at, i = 1; at < open; at += SHAKE.step, i++) {
      this.cue(at, () => {
        whole.setX(at + SHAKE.step >= open ? 0 : (i % 2 ? 1 : -1) * SHAKE.far);
        this.speaker.play("tick", i * 70);
      });
    }
    if (late) for (const [side, y, at] of FIREWORKS) this.cue(at, () => this.firework(MIDDLE + side * this.plan.wide, y));
    this.cue(open, () => {
      this.unseal();
      this.speaker.play("open");
      this.speaker.play(song);
    });
    this.cue(open + RAIN, () => this.shower());
    if (late) {
      this.cue(open + late, () => {
        this.spread(true);
        this.speaker.play("beam");
      });
    }
    const last = this.order.length - 1;
    this.order.forEach((_, i) => {
      this.cue(open + spin + i * LAND.step + (i && i === last ? LAND.last - LAND.step : 0), () => {
        if (i < last) this.speaker.play(`land_${this.kindOf(i)}`, SCALE[i]);
        this.land(i);
      });
    });
    this.cues.sort(([a], [b]) => a - b);
    return this.opened;
  }

  tap() {
    if (this.openedAt === Infinity) this.openAll();
    else if (this.now - this.openedAt > GUARD) this.close();
  }

  async leave() {
    await this.closed;
    await new Promise<void>((done) => this.tween(this.stage, { alpha: 0, duration: LEAVE, onComplete: () => done() }));
  }

  private openAll() {
    this.cues.length = 0;
    this.speaker.stop("pod");
    this.shell.tweens.killTweensOf(this.pod);
    this.pod.setPosition(POD.x, POD.y).setScale(1);
    if (!this.isUnsealed) this.unseal();
    if (this.lines.some(({ from }) => from === Infinity)) this.spread(true);
    this.order.forEach((_, i) => this.land(i));
  }

  private tick(delta: number) {
    this.now += delta;
    while (this.cues.length && this.cues[0][0] <= this.now) this.cues.shift()![1]();
    if (!this.stage.scene) return;
    this.warm(delta);
    if (this.lines.some(({ from }) => from <= this.now)) this.shine();
    for (const line of this.lines) this.roll(line, delta);
    this.twirl();
    for (const blob of this.sky.list as Phaser.GameObjects.Image[]) {
      blob.y += delta * 0.36;
      if (blob.y > HEIGHT + 200) blob.setPosition(Math.random() * WIDTH, -200);
    }
  }

  private warm(delta: number) {
    if (!this.isUnsealed) return;
    const isOpen = this.openedAt < Infinity;
    this.heat = Phaser.Math.Clamp(this.heat + (isOpen ? -delta / GLOW.cool : delta / GLOW.ms), 0, 1);
    this.glow.setAlpha(this.heat * GLOW.alpha);
    this.sky.setAlpha(this.heat);
    if (this.dawn === 1) return;
    this.dawn = Math.min(1, this.dawn + delta / (isOpen ? GLOW.cool : GLOW.ms));
    this.paint();
  }

  private paint() {
    const { scene, city } = this;
    const { top, bottom } = INSIDE;
    const wide = this.plan.wide - FRAME.rim * 2;
    const left = MIDDLE - wide / 2;
    const tint = ([night, day]: number[]) => {
      const { r, g, b } = Phaser.Display.Color.Interpolate.ColorWithColor(toned(night), toned(day), 100, this.dawn * 100);
      return Phaser.Display.Color.GetColor(r, g, b);
    };
    const band = Math.ceil((bottom - top) / SKY.length / PX) * PX;
    scene.clear();
    SKY.forEach((pair, i) => scene.fillStyle(tint(pair)).fillRect(left, top + i * band, wide, Math.min(band, bottom - top - i * band)));
    for (const isNear of [false, true]) {
      const towers = city.filter((tower) => tower.isNear === isNear);
      scene.fillStyle(tint(isNear ? NEAR : FAR));
      for (const { x, wide: w, tall } of towers) scene.fillRect(left + x, GROUND - tall, w, tall);
      scene.fillStyle(tint(PANE), isNear ? 0.75 : 0.4);
      for (const { x, tall, panes } of towers) for (const pane of panes) scene.fillRect(left + x + pane.x, GROUND - tall + pane.y, 6, 9);
    }
    scene.fillStyle(tint(PAVE)).fillRect(left, GROUND, wide, bottom - GROUND).fillStyle(tint(CURB)).fillRect(left, GROUND, wide, PX);
  }

  private build() {
    const wide = this.plan.wide - FRAME.rim * 2;
    const towers: Tower[] = [];
    for (const isNear of [false, true]) {
      for (let x = 0; x < wide; ) {
        const w = Math.min(snap(Phaser.Math.Between(60, 105)), wide - x);
        const tall = snap(isNear ? Phaser.Math.Between(60, 156) : Phaser.Math.Between(150, 264));
        const panes: Spot[] = [];
        for (let y = 15; y < tall - 15; y += 24) for (let at = 12; at < w - 12; at += 18) if (Math.random() < 0.55) panes.push({ x: at, y });
        towers.push({ x, wide: w, tall, isNear, panes });
        x += w + (isNear ? snap(Phaser.Math.Between(0, 45)) : 0);
      }
    }
    return towers;
  }

  private unseal() {
    this.isUnsealed = true;
    this.pod.removeAll(true);
    const lid = this.image(`pod_${this.grade}_lid`, POD.x, POD.y);
    this.stage.addAt(lid, this.stage.getIndex(this.light));
    this.tween(lid, { y: POD.y - POD.lift, duration: 120, yoyo: true, ease: "Quad.easeOut" });
    this.pod.add(this.image(`pod_${this.grade}_base`, 0, 0));
    this.flash(0.9);
    this.isTied = true;
    this.fountain = this.particles(POD.x, POD.mouth, { speed: { min: 420, max: 960 }, angle: { min: -128, max: -52 }, gravityY: 1350, lifespan: 1800, frequency: this.plan.late ? 24 : 42 });
    this.front.add(this.fountain);
    this.spread(false);
  }

  private spread(late: boolean) {
    for (const line of this.lines) {
      if (Boolean(line.late) !== late) continue;
      line.from = this.now;
      const count = Math.ceil(this.reachOf(line.angle) / REEL.gap);
      for (let i = 0; i < count; i++) {
        const [atlas, frame] = this.any();
        const image = new Phaser.GameObjects.Image(this.shell, POD.x, POD.mouth, atlas, frame).setAlpha(0);
        this.reel.add(image);
        line.goods.push({ image, far: i * REEL.gap });
      }
    }
    if (late) this.flash(0.5);
  }

  private turnOf({ angle, late, from }: Line) {
    return late ? lerp(Math.sign(angle) * 88, angle, ease((this.now - from) / FAN.sweep)) : angle;
  }

  private reachOf(angle: number) {
    const side = this.plan.wide / 2 - FRAME.rim;
    const up = POD.mouth - INSIDE.top;
    const slant = Math.abs(Math.sin(rad(angle)));
    return Math.min(up / Math.max(Math.cos(rad(angle)), 0.05), slant ? side / slant : Infinity);
  }

  private shine() {
    const { light } = this;
    const left = MIDDLE - this.plan.wide / 2 + FRAME.rim;
    const right = MIDDLE + this.plan.wide / 2 - FRAME.rim;
    light.clear();
    for (const line of this.lines) {
      if (line.from > this.now) continue;
      const turn = rad(this.turnOf(line));
      const grown = ease((this.now - line.from) / FAN.grow);
      const top = POD.mouth - (POD.mouth - INSIDE.top) * grown;
      const half = line.half / Math.cos(turn);
      light.fillStyle(line.color, 0.8);
      for (let y = POD.mouth - PX; y >= top; y -= PX) {
        const up = POD.mouth - y;
        const middle = MIDDLE + up * Math.tan(turn);
        const neck = Math.min(1, 0.55 + up / 260);
        const a = Phaser.Math.Clamp(snap(middle - half * neck), left, right);
        const b = Phaser.Math.Clamp(snap(middle + half * neck), left, right);
        if (b > a) light.fillRect(a, y, b - a, PX);
      }
    }
  }

  private roll(line: Line, delta: number) {
    if (line.from > this.now) return;
    const turn = rad(this.turnOf(line));
    const reach = this.reachOf(line.angle);
    const total = line.goods.length * REEL.gap;
    const grown = ease((this.now - line.from) / FAN.grow) * reach;
    for (const each of line.goods) {
      each.far += (delta * REEL.speed) / 1000;
      if (each.far >= total) {
        each.far -= total;
        each.image.setTexture(...this.any());
      }
      const { image, far } = each;
      const isSeen = !line.shut && far < Math.min(grown, reach - REEL.margin);
      image.setPosition(snap(POD.x + Math.sin(turn) * far), snap(POD.mouth - Math.cos(turn) * far));
      image.setScale(lerp(REEL.near, REEL.far, Math.min(1, far / REEL.full)) * (32 / image.width));
      image.setAlpha(isSeen ? Math.min(1, far / 60) : 0);
    }
  }

  private twirl() {
    const { ribbon, plan } = this;
    ribbon.clear();
    if (!this.isTied) return;
    const age = this.now - plan.open;
    const place = (at: number, i: number) => {
      const lap = (at % RIBBON.lap) / RIBBON.lap;
      const rise = 0.5 - 0.5 * Math.cos(lap * Math.PI * 2);
      const bloom = Phaser.Math.SmoothStep(rise, 0.72, 1);
      const angle = at * RIBBON.spin * (1 + (i >> 1) * 0.06) + i * Math.PI + (i >> 1) * 0.7;
      const round = lerp(RIBBON.narrow * Math.min(1, 0.35 + rise * 2), plan.loop, bloom) * (1 - (i >> 1) * 0.12);
      return { x: MIDDLE + Math.cos(angle) * round, y: POD.mouth - 12 - rise * 540 + Math.sin(angle) * round * RIBBON.tilt };
    };
    ribbon.fillStyle(0xffffff);
    for (let i = 0; i < plan.ribbons; i++) {
      let at = age;
      let { x, y } = place(at, i);
      while (at > 0 && at > age - RIBBON.trail) {
        const next = place(at - 6, i);
        const far = Math.hypot(next.x - x, next.y - y);
        const size = snap(Math.max(PX, RIBBON.thick * (1 - (age - at) / RIBBON.trail)));
        for (let gone = 0; gone < far; gone += Math.max(PX, size * 0.6)) ribbon.fillRect(snap(lerp(x, next.x, gone / far) - size / 2), snap(lerp(y, next.y, gone / far) - size / 2), size, size);
        ({ x, y } = next);
        at -= 6;
      }
    }
  }

  private land(i: number) {
    if (this.landed.has(i)) return;
    this.landed.add(i);
    const { shell, plan, medals } = this;
    const draw = this.draws[this.order[i]];
    const [angle, far] = plan.stops[i];
    const x = snap(POD.x + Math.sin(rad(angle)) * far);
    const y = snap(POD.mouth - Math.cos(rad(angle)) * far);
    this.lines.find((each) => each.angle === angle)!.shut = true;
    const kind = this.kindOf(i);
    const burst = new Phaser.GameObjects.Sprite(shell, x, y, SHOW).setScale(plan.medal * 2).play(`${SHOW}:burst_${draw.is_duplicate ? "common" : kind}`);
    burst.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => burst.destroy());
    const medal = new Phaser.GameObjects.Container(shell, x, y);
    if (!draw.is_duplicate) medal.add(new Phaser.GameObjects.Sprite(shell, 0, 0, SHOW).setScale(plan.medal).play(`${SHOW}:gleam_idle`));
    const [slot, name] = draw.item_key.split("/") as [Slot, string];
    const [atlas, frame] = picturesOf(slot, this.look.body, name).at(-1)!;
    const picture = new Phaser.GameObjects.Image(shell, 0, 0, atlas, frame);
    medal.add([this.image(`medal_${kind}`, 0, 0, plan.medal), picture.setScale((plan.medal * 32) / picture.width).setAlpha(draw.is_duplicate ? 0.45 : 1)]);
    medals.add([burst, medal.setScale(1.7)]);
    this.tween(medal, { scale: 1, duration: 170, ease: "Back.easeOut" });
    const tag = this.tag(draw, wearName(slot, name)).setPosition(x, y + plan.medal * 24 - TAG.up);
    this.tags.add(tag.setAlpha(0));
    this.tween(tag, { alpha: 1, delay: 120, duration: 120 });
    if (i < this.order.length - 1) return;
    this.climax(x, y);
    this.settle();
  }

  private tag({ grade, is_duplicate }: GachaDraw, words: string) {
    const { shell, plan } = this;
    const isOne = plan === ONE;
    const size = isOne ? SIZE.body : SIZE.small;
    const name = clip(text(shell, words, { size: isOne ? SIZE.title : SIZE.body, bold: true, ...(is_duplicate ? { color: FADED } : {}) }), plan.name);
    const rank = text(shell, GRADES.get(grade) ?? grade, { size, color: COLORS[grade] });
    const state = text(shell, !is_duplicate ? "새 상품" : isOne ? "꽝! 이미 가진 상품" : "꽝", { size, color: is_duplicate ? WINE : SOFT });
    const row = rank.width + TAG.gap + state.width;
    const wide = ceil3(Math.max(name.width, row) + TAG.pad * 2);
    const left = -Math.round(row / 2);
    const under = TAG.tall + name.height;
    return new Phaser.GameObjects.Container(shell, 0, 0, [
      new Skin(shell, "tip", wide, ceil3(under + rank.height + TAG.tall)).setPosition(-Math.round(wide / 2), 0),
      name.setPosition(-Math.round(name.width / 2), TAG.tall),
      rank.setPosition(left, under),
      state.setPosition(left + rank.width + TAG.gap, under),
    ]);
  }

  private climax(x: number, y: number) {
    const { shell, plan, stage, medals } = this;
    const beam = new Phaser.GameObjects.Rectangle(shell, MIDDLE, INSIDE.top, plan.beams[0].half * 2, POD.mouth - INSIDE.top, 0xffffff).setOrigin(0.5, 0);
    const star = this.image("nova", x, y, 3);
    const ring = new Phaser.GameObjects.Graphics(shell, { x, y });
    stage.addAt(beam, stage.getIndex(this.pod));
    medals.add([star, ring]);
    this.tween(beam, { alpha: 0, scaleX: 0.3, duration: 420, ease: "Quad.easeIn", onComplete: () => beam.destroy() });
    this.tween(star, { scale: 9, alpha: { from: 1, to: 0 }, duration: 480, ease: "Quad.easeOut", onComplete: () => star.destroy() });
    const wave = { r: 60, thick: 15 };
    this.tween(wave, {
      r: plan.wide * 0.62,
      thick: 3,
      duration: 480,
      ease: "Quad.easeOut",
      onUpdate: () => ring.scene && ring.clear().lineStyle(wave.thick, 0xffffff, 0.9).strokeCircle(0, 0, wave.r),
      onComplete: () => ring.destroy(),
    });
  }

  private settle() {
    this.openedAt = this.now;
    this.isTied = false;
    this.speaker.stop(this.plan.song);
    this.speaker.play(`fanfare_${this.kindOf(this.order.length - 1)}`);
    this.fountain?.stop();
    this.rain?.stop();
    const total = this.draws.length;
    const won = this.draws.filter(({ is_duplicate }) => !is_duplicate).length;
    const blank = won < total ? `꽝 ${total - won}개` : "";
    this.write(this.title, total === 1 ? (won ? "새 상품!" : "꽝!") : [won ? `새 상품 ${won}개` : "", blank].filter(Boolean).join(", "), TITLE);
    this.write(this.note, "화면을 누르면 돌아갑니다.", NOTE);
    this.open();
  }

  private flash(alpha: number) {
    const wide = this.plan.wide - FRAME.rim * 2;
    const sheet = new Phaser.GameObjects.Rectangle(this.shell, MIDDLE - wide / 2, INSIDE.top, wide, INSIDE.bottom - INSIDE.top, 0xffffff, alpha).setOrigin(0);
    this.stage.addAt(sheet, this.stage.getIndex(this.pod));
    this.tween(sheet, { alpha: 0, duration: 240, onComplete: () => sheet.destroy() });
  }

  private firework(x: number, y: number) {
    const spark = new Phaser.GameObjects.Particles.ParticleEmitter(this.shell, x, y, SHOW, {
      frame: ["spark_1", "spark_2"],
      tint: TINTS,
      speed: { min: 90, max: 660 },
      angle: { min: 0, max: 360 },
      gravityY: 330,
      scale: { start: PX, end: PX, ease: "Linear" },
      alpha: { start: 1, end: 0, ease: "Expo.easeIn" },
      lifespan: { min: 700, max: 1300 },
      emitting: false,
    });
    this.front.add(spark);
    spark.explode(90, 0, 0);
    this.speaker.play("spark", Phaser.Math.Between(-300, 300));
  }

  private shower() {
    this.rain = this.particles(0, -30, { x: { min: 0, max: WIDTH }, speedY: { min: 420, max: 780 }, speedX: { min: -60, max: 60 }, lifespan: 2600, frequency: this.plan.late ? 30 : 66 });
    this.stage.addAt(this.rain, this.stage.getIndex(this.medals));
  }

  private particles(x: number, y: number, how: Phaser.Types.GameObjects.Particles.ParticleEmitterConfig) {
    return new Phaser.GameObjects.Particles.ParticleEmitter(this.shell, x, y, SHOW, { anim: [`${SHOW}:token_gold_idle`, `${SHOW}:token_silver_idle`], scale: PX, ...how });
  }

  private kindOf(i: number) {
    const { grade, is_duplicate } = this.draws[this.order[i]];
    return is_duplicate ? "blank" : (grade.toLowerCase() as Lowercase<GachaDraw["grade"]>);
  }

  private get grade() {
    return this.draws[this.order.at(-1)!].grade.toLowerCase();
  }

  private pool() {
    const { body } = this.look;
    const fits = catalog.items.filter(({ avatar_keys }) => avatar_keys.includes(body));
    return Phaser.Utils.Array.Shuffle(fits)
      .slice(0, 60)
      .map(({ slot, item_key }) => picturesOf(slot as Slot, body, item_key.slice(slot.length + 1)).at(-1) as [string, string]);
  }

  private any() {
    return this.goods[Math.floor(Math.random() * this.goods.length)];
  }

  private write(label: Phaser.GameObjects.Text, words: string, y: number) {
    label.setText(words).setPosition(Math.round(MIDDLE - label.width / 2), Math.round(y - label.height / 2));
  }

  private image(frame: string, x: number, y: number, scale = PX) {
    return new Phaser.GameObjects.Image(this.shell, x, y, SHOW, frame).setScale(scale);
  }

  private cue(at: number, act: () => void) {
    this.cues.push([at, act]);
  }

  private tween(targets: object, how: Omit<Phaser.Types.Tweens.TweenBuilderConfig, "targets">) {
    this.shell.tweens.add({ targets, ...how });
  }
}
