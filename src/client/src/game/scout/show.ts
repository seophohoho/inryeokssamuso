import * as Phaser from "phaser";
import { HEIGHT, PX, WIDTH } from "../size";
import { SCOUT, Speaker, type Loop } from "../sounds";
import { closeField } from "../ui/field";
import { outline, text } from "../ui/flow";
import { dropSkins } from "../ui/skin";
import { CREAM } from "../ui/theme";
import { levelOf, type Options } from "../world/options";
import { Dossier, FACE, dropFaces, fold, introOf, likeness, loadFace, type Desk, type Recruit } from "./dossier";

const SHOW = "scout_show";
const LOOPS = ["guide_search", "sheet_fall", "page_fall"];
const DARK = 0x21151a;
const GLOW = [255, 243, 204] as const;
const GUIDE = { x: 205, top: -40, loops: 3, wind: 170, kick: 300 };
const HAND = { x: 200, rise: 90, ms: 350 };
const PACK = { x: 45, y: 30, w: 150, strip: 28 };
const TEAR = { x: (HAND.x + PACK.x) * PX, y: (PACK.y + PACK.strip) * PX, w: PACK.w * PX, band: 120, near: 0.12, lead: 34, above: 66 };
const PEEL = { rate: 0.06, most: 7 };
const CRUMB = { every: 5, ms: 1300, pull: 950, inks: [0xc49960, 0xa67a49, 0xf1e8d8] };
const LID = { x: 0.5, y: 44 / 360, ms: 1100, drift: 40, hop: 56, fall: 470, spin: 82 };
const BEAM = { h: 64, grow: 380, hold: 900, pan: 800, drop: 420, leave: 450, past: 48 };
const ADD = Phaser.BlendModes.ADD;
const MOUTH = { x: WIDTH / PX / 2, y: PACK.y + PACK.strip - 4 };
const TIP = 96;
const PILLAR = [
  { body: "beam", tip: "tail", left: 576, size: 6, wide: 128, tall: 96, speed: 0, alpha: 0.13, add: true, lower: 40, held: true },
  { body: "beam", tip: "tail", left: 704, size: 4, wide: 128, tall: 96, speed: 0, alpha: 0.15, add: true, lower: 24, held: true },
  { body: "beam", tip: "tail", left: 768, size: 3, wide: 128, tall: 96, speed: 1.2, alpha: 1, add: false, lower: 0, held: false },
  { body: "core", tip: "wick", left: 900, size: 3, wide: 40, tall: 56, speed: 2.2, alpha: 1, add: false, lower: -26, held: false },
];
const BURST = { recoil: 40, settle: 280, shake: 150, power: 0.006, motes: 36, slow: 420, fast: 1500, pull: 2600, life: 900, lean: 1.25, wide: 40 };
const FLARE = { x: 64, y: 64 };
const RING = { x: 100, y: 34 };
const GLINT = { wide: 130, tall: 9, open: 110, hold: 160, fade: 420 };
const FAN = { beat: 230, alpha: 0.75, rise: 220 };
const BLOOM = { alpha: 0.12, beat: 85, sizes: [4, 3, 2, 1] };
const SHINE = { up: 6, alpha: 0.6 };
const DUST = { every: 26, spread: 84, slow: 700, fast: 1500, life: 800, near: 70, far: 150, drift: 240, lift: 300, tall: 90 };
const SPARK = { near: 36, far: 110 };
const RUSH = { every: 36, ms: 260, alpha: 0.45, gap: 84, tall: 44, short: 3, long: 6 };
const HALO = { y: -8, hold: 420, fade: 1500, rest: 0.3 };
const SHAFT = { alpha: 0.5, rise: 260, beat: 520, stretch: 1.2 };
const SHAFTS = [
  { x: -170, kind: 1, left: true },
  { x: -110, kind: 0, left: true },
  { x: -40, kind: 1, left: true },
  { x: 20, kind: 1, left: false },
  { x: 86, kind: 0, left: false },
  { x: 150, kind: 1, left: false },
];
const GLITTER = { every: 120, wide: 170, tall: 70, slow: 60, fast: 170, pull: 120, life: 1500 };
const SHEET = { top: -60, speed: 0.3, extra: 0.1, late: 110, sway: 9 };
const WAKE = [
  { stretch: 1, alpha: 0.2 },
  { stretch: 0.5, alpha: 0.18 },
];
const LONG = 128;
const SPOT = { x: 200, y: 30, cone: 0.13 };
const FLOOR = { x: 266, y: 256, from: -120, ms: 480, rest: 260 };
const WORDS = { size: 48, width: 1320, line: 72, speed: 1.3, least: 360, hold: 650 };
const SHOT = { ms: 260, drift: 42 };
const SHOTS = [
  { zoom: 8 / 3, x: 0.5, y: 0.34, dx: 1, dy: 0 },
  { zoom: 10 / 3, x: 0.44, y: 0.3, dx: -1, dy: 0 },
  { zoom: 8 / 3, x: 0.5, y: 0.62, dx: 0, dy: -1 },
  { zoom: 4, x: 0.55, y: 0.33, dx: 0, dy: 1 },
];
const SLAM = { from: 1.16, ms: 170, flash: 220, shake: 170, power: 0.007, rise: 24, talk: 200, guard: 350 };
const HINT = "왼쪽 바깥에서 오른쪽 끝까지 그어 봉투를 뜯으세요";
const LOUD = {
  tense: 0.8, theme: 0.55, tear: 0.9, crash: 1, rustle: 0.7, whip: 0.8, rip: 1, flap: 0.7, beam: 0.9,
  fall: 0.45, spot: 0.8, land: 0.8, slam: 1, blip: 0.35, chime: 0.8, cut: 0.7, turn: 0.5, fail: 0.8,
};
const TUNE = { rustle: [-200, 0, 150], cut: [0, 200, 400, 700], line: 200, fall: 60, blip: 60 };
const HUSH = { ms: 320, cool: 140, early: 120 };
const TAP = 12;
const PENDING = "서류를 가져오는 중입니다.";
const QUIET = SCOUT.filter((name) => name !== "scout_fail");

type Cue = Exclude<keyof typeof LOUD, "tense" | "theme" | "tear">;

const at = (value: number) => value * PX;

type Tick = (delta: number) => void;

interface Held {
  hand: Phaser.GameObjects.Container;
  packet: Phaser.GameObjects.Image;
}

interface Light {
  top: number;
  bottom: number;
  loose: boolean;
  rays: Phaser.Time.TimerEvent;
  glow: Phaser.GameObjects.Container;
}

interface Mote {
  dot: Phaser.GameObjects.Image;
  x: number;
  y: number;
  vx: number;
  vy: number;
  pull: number;
  age: number;
  life: number;
}

export interface Scout {
  cast: Promise<Recruit[]>;
  desk: Desk;
}

export class ScoutScene extends Phaser.Scene {
  isOpen = false;
  private scout!: Scout;
  private cover!: Phaser.GameObjects.Rectangle;
  private far!: Phaser.GameObjects.Container;
  private stage!: Phaser.GameObjects.Container;
  private ticks = new Set<Tick>();
  private light: Light | null = null;
  private motes: Mote[] = [];
  private faces = new Map<string, Promise<string | null>>();
  private song: Loop | null = null;
  private themed = false;
  private unbind: (() => void) | null = null;
  private readonly speaker: Speaker;

  constructor(private readonly options: Options) {
    super("scout");
    this.speaker = new Speaker(this, options);
  }

  show(from: Phaser.Scene, scout: Scout) {
    if (this.isOpen) return;
    this.isOpen = true;
    this.scout = scout;
    from.scene.launch("scout");
  }

  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    this.scene.stop();
  }

  fail() {
    this.close();
    this.hit("fail");
  }

  create() {
    if (!this.isOpen) return;
    closeField();
    this.ticks = new Set();
    this.light = null;
    this.motes = [];
    this.faces = new Map();
    this.song = null;
    this.themed = false;
    this.unbind = null;
    if (levelOf(this.options, "sound")) this.speaker.load(...SCOUT);
    this.cover = this.add.rectangle(0, 0, WIDTH, HEIGHT, DARK).setOrigin(0).setInteractive({ cursor: "default" });
    this.far = this.add.container();
    this.stage = this.add.container();
    const strips = this.textures.get(SHOW).customData as { animations: Record<string, [string, number][]> };
    for (const [name, frames] of Object.entries(strips.animations)) {
      const key = `${SHOW}:${name}`;
      if (this.anims.exists(key)) continue;
      this.anims.create({ key, frames: frames.map(([frame, duration]) => ({ key: SHOW, frame, duration })), repeat: LOOPS.includes(name) ? -1 : 0 });
    }
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      dropSkins(this);
      dropFaces(this);
      this.speaker.stop(...QUIET);
    });
    this.scene.bringToTop();
    void this.play();
  }

  update(_time: number, delta: number) {
    for (const tick of [...this.ticks]) tick(delta);
    this.drift(delta);
  }

  private async play() {
    const { scout } = this;
    let skipped = await this.skippable(async () => {
      await this.search();
      const held = await this.offer();
      await this.tear(held);
      await this.ascend(held);
    });
    if (skipped) this.pend();
    const cast = await scout.cast;
    if (!this.isOpen || this.scout !== scout) return;
    if (!cast.length) return this.close();
    for (const { user_id, photo_url } of cast) if (photo_url) this.faces.set(user_id, loadFace(this, photo_url).catch(() => null));
    for (const [i, recruit] of cast.entries()) {
      const last = i === cast.length - 1;
      if (!skipped)
        await this.skippable(async () => {
          if (i === 0) await this.rain(cast.length);
          if (last) await this.finale(recruit);
          else await this.land();
        });
      skipped = false;
      await this.reveal(recruit, last ? "화면을 누르면 닫습니다." : `화면을 누르면 다음 서류   ${i + 1} / ${cast.length}`);
    }
    await this.hush();
    this.close();
  }

  private skippable(film: () => Promise<void>) {
    return new Promise<boolean>((done) => {
      const { input } = this;
      let armed = false;
      const down = () => (armed = true);
      const up = (pointer: Phaser.Input.Pointer) => {
        if (!armed || pointer.getDistance() > TAP) return;
        off();
        this.cut();
        done(true);
      };
      const off = () => input.off("pointerdown", down).off("pointerup", up);
      input.on("pointerdown", down).on("pointerup", up);
      void film().then(() => {
        off();
        done(false);
      });
    });
  }

  private cut() {
    this.unbind?.();
    this.clear();
    this.cameras.main.resetFX();
    this.speaker.stop(...QUIET.filter((name) => !this.themed || name !== "scout_theme"));
    if (this.themed) return;
    this.themed = true;
    this.song = this.speaker.loop("scout_theme", LOUD.theme);
  }

  private pend() {
    this.clear(true);
    const words = outline(text(this, PENDING, { color: CREAM, bold: true }));
    this.stage.add(words.setPosition(Math.round((WIDTH - words.width) / 2), Math.round((HEIGHT - words.height) / 2)));
  }

  private hit(cue: Cue, detune = 0) {
    this.speaker.play(`scout_${cue}`, detune, LOUD[cue]);
  }

  private hush() {
    const { song } = this;
    if (!song) return Promise.resolve();
    return new Promise<void>((done) => {
      this.tweens.addCounter({ from: 1, to: 0, duration: HUSH.ms, onUpdate: (tween) => song.turn(tween.getValue() ?? 0), onComplete: () => done() });
    });
  }

  private clear(sky = false) {
    this.tweens.killAll();
    this.time.removeAllEvents();
    this.ticks.clear();
    this.light = null;
    this.motes = [];
    this.far.removeAll(true);
    this.stage.removeAll(true);
    if (sky) for (let x = 0; x < WIDTH / PX; x += 64) this.image("sky", x, 0, this.far);
  }

  private image(frame: string, x: number, y: number, box: Phaser.GameObjects.Container = this.stage) {
    const made = new Phaser.GameObjects.Image(this, at(x), at(y), SHOW, frame).setOrigin(0).setScale(PX);
    box.add(made);
    return made;
  }

  private sprite(name: string, x: number, y: number, box: Phaser.GameObjects.Container = this.stage) {
    const made = new Phaser.GameObjects.Sprite(this, at(x), at(y), SHOW).setOrigin(0).setScale(PX);
    box.add(made);
    return made.play(`${SHOW}:${name}`);
  }

  private pop(name: string, x: number, y: number, box?: Phaser.GameObjects.Container) {
    const made = this.sprite(name, x, y, box);
    made.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => made.destroy());
    return made;
  }

  private fling(box: Phaser.GameObjects.Container, x: number, y: number, vx: number, vy: number, pull: number, life: number) {
    const dot = new Phaser.GameObjects.Image(this, 0, 0, SHOW, `mote_${Phaser.Math.Between(0, 2)}`).setOrigin(0).setScale(PX).setBlendMode(ADD).setVisible(false);
    box.add(dot);
    this.motes.push({ dot, x, y, vx, vy, pull, age: 0, life });
  }

  private drift(delta: number) {
    const step = delta / 1000;
    this.motes = this.motes.filter((mote) => {
      if (!mote.dot.active) return false;
      mote.age += delta;
      if (mote.age >= mote.life) {
        mote.dot.destroy();
        return false;
      }
      mote.vy += mote.pull * step;
      mote.x += mote.vx * step;
      mote.y += mote.vy * step;
      mote.dot
        .setPosition(Math.round(mote.x / PX) * PX, Math.round(mote.y / PX) * PX)
        .setAlpha(Math.min(1, (1 - mote.age / mote.life) * 2.5))
        .setVisible(true);
      return true;
    });
  }

  private wait(ms: number) {
    return new Promise<void>((done) => this.time.delayedCall(ms, done));
  }

  private move(config: Phaser.Types.Tweens.TweenBuilderConfig) {
    return new Promise<void>((done) => this.tweens.add({ ...config, onComplete: () => done() }));
  }

  private run(sprite: Phaser.GameObjects.Sprite, name: string) {
    const done = new Promise<void>((finish) => sprite.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => finish()));
    sprite.play(`${SHOW}:${name}`);
    return done;
  }

  private flash(ms: number) {
    this.cameras.main.flash(ms, ...GLOW);
  }

  private async search() {
    this.clear();
    const guide = this.sprite("guide_search", GUIDE.x, GUIDE.top);
    this.cameras.main.fadeIn(260, 0, 0, 0);
    this.song = this.speaker.loop("scout_tense", LOUD.tense);
    this.hit("rustle", TUNE.rustle[0]);
    await new Promise<void>((done) => {
      let turns = 0;
      const count = () => {
        turns += 1;
        if (turns < GUIDE.loops) return this.hit("rustle", TUNE.rustle[turns]);
        guide.off(Phaser.Animations.Events.ANIMATION_REPEAT, count);
        done();
      };
      guide.on(Phaser.Animations.Events.ANIMATION_REPEAT, count);
    });
    this.tweens.add({ targets: guide, y: 0, delay: GUIDE.wind, duration: GUIDE.kick, ease: "Back.easeOut" });
    this.time.delayedCall(GUIDE.wind, () => this.hit("whip"));
    this.time.delayedCall(GUIDE.wind + GUIDE.kick - 80, () => {
      this.cameras.main.shake(130, 0.004);
      this.song?.stop();
      this.hit("crash");
      this.themed = true;
      this.song = this.speaker.loop("scout_theme", LOUD.theme);
    });
    await this.run(guide, "guide_raise");
  }

  private async offer(): Promise<Held> {
    this.clear(true);
    this.flash(180);
    const hand = new Phaser.GameObjects.Container(this, at(HAND.x), at(HAND.rise));
    this.stage.add(hand);
    this.image("grip", 0, 0, hand);
    const packet = this.image("packet", 0, 0, hand);
    this.image("thumb", 0, 0, hand);
    await this.move({ targets: hand, y: 0, duration: HAND.ms, ease: "Quad.easeOut" });
    return { hand, packet };
  }

  private tear({ hand, packet }: Held) {
    const line = PACK.y + PACK.strip;
    packet.setFrame("packet_open");
    const rip = this.image("rip", PACK.x, line - 5, hand).setCrop(0, 0, 0, 11);
    const rest = this.image("packet_top", 0, 0, hand);
    const peel = this.image("packet_top", 0, 0, hand).setVisible(false);
    const tip = this.sprite("twinkle", 0, 0, hand).setVisible(false);
    tip.play({ key: `${SHOW}:twinkle`, repeat: -1 });
    const ghost = this.sprite("twinkle", PACK.x - TEAR.lead, line - 7, hand);
    ghost.play({ key: `${SHOW}:twinkle`, repeat: -1 });
    this.tweens.add({ targets: ghost, x: at(PACK.x + PACK.w - 7), duration: 1000, ease: "Sine.easeInOut", repeat: -1, repeatDelay: 500 });
    const hint = outline(text(this, HINT, { color: CREAM, bold: true }));
    this.stage.add(hint.setPosition(Math.round(TEAR.x + TEAR.w / 2 - hint.width / 2), at(PACK.y) - TEAR.above));
    this.tweens.add({ targets: hint, alpha: 0.35, duration: 700, yoyo: true, repeat: -1 });
    const crumb = (x: number, y: number) => {
      const bit = new Phaser.GameObjects.Rectangle(this, x, y, PX * Phaser.Math.Between(1, 2), PX, Phaser.Utils.Array.GetRandom(CRUMB.inks)).setOrigin(0);
      this.stage.add(bit);
      const vx = Phaser.Math.Between(-90, 110);
      const vy = Phaser.Math.Between(-280, -90);
      this.tweens.addCounter({
        from: 0,
        to: CRUMB.ms / 1000,
        duration: CRUMB.ms,
        onUpdate: (tween) => {
          const now = tween.getValue() ?? 0;
          bit.setPosition(Math.round((x + vx * now) / PX) * PX, Math.round((y + vy * now + CRUMB.pull * now * now) / PX) * PX);
        },
        onComplete: () => bit.destroy(),
      });
    };
    const scratch = this.speaker.loop("scout_tear", LOUD.tear);
    scratch?.turn(0);
    let heat = 0;
    const cool: Tick = (delta) => {
      heat = Math.max(0, heat - delta / HUSH.cool);
      scratch?.turn(heat);
    };
    this.ticks.add(cool);
    return new Promise<void>((done) => {
      const { input } = this;
      let torn = 0;
      let held = false;
      let crumbs = 0;
      const reach = (pointer: Phaser.Input.Pointer) => Phaser.Math.Clamp((pointer.x - TEAR.x) / TEAR.w, 0, 1);
      const draw = () => {
        const cut = Math.round(torn * PACK.w);
        rip.setCrop(0, 0, cut, 11);
        rest.setCrop(PACK.x + cut, 0, 240 - PACK.x - cut, 360);
        peel
          .setVisible(cut > 0)
          .setCrop(0, 0, PACK.x + cut, 360)
          .setOrigin((PACK.x + cut) / 240, line / 360)
          .setPosition(at(PACK.x + cut), at(line))
          .setAngle(Math.min(PEEL.most, cut * PEEL.rate));
        tip.setVisible(held && cut > 0).setPosition(at(PACK.x + cut - 7), at(line - 7));
        hint.setVisible(!held);
        ghost.setVisible(!held);
        for (; crumbs < Math.floor(cut / CRUMB.every); crumbs += 1) crumb(TEAR.x + at(cut), TEAR.y);
      };
      const pull = (pointer: Phaser.Input.Pointer) => {
        const far = reach(pointer);
        if (far > torn) heat = 1;
        torn = Math.max(torn, far);
        draw();
        if (torn < 1) return;
        this.unbind?.();
        this.tweens.killTweensOf([hint, ghost]);
        for (const each of [tip, ghost, hint, rest, peel]) each.destroy();
        this.ticks.delete(cool);
        scratch?.stop();
        this.hit("rip");
        done();
      };
      const down = (pointer: Phaser.Input.Pointer) => {
        if (Math.abs(pointer.y - TEAR.y) > TEAR.band || pointer.x > TEAR.x + (torn + TEAR.near) * TEAR.w) return;
        held = true;
        pull(pointer);
      };
      const drag = (pointer: Phaser.Input.Pointer) => {
        if (held) pull(pointer);
      };
      const up = () => {
        if (!held) return;
        held = false;
        draw();
      };
      input.on("pointerdown", down).on("pointermove", drag).on("pointerup", up);
      this.unbind = () => {
        input.off("pointerdown", down).off("pointermove", drag).off("pointerup", up);
        this.unbind = null;
      };
    });
  }

  private async ascend({ hand }: Held) {
    const mouth = at(MOUTH.y);
    const side = () => (Math.random() < 0.5 ? -1 : 1);
    this.flash(160);
    this.cameras.main.shake(BURST.shake, BURST.power);
    this.hit("flap");
    this.hit("beam");
    const shine = this.image("shine", PACK.x, PACK.y + PACK.strip - SHINE.up, hand).setBlendMode(ADD).setAlpha(0);
    const lid = this.image("packet_top", 240 * LID.x, 360 * LID.y, hand).setOrigin(LID.x, LID.y);
    this.tweens.addCounter({
      from: 0,
      to: 1,
      duration: LID.ms,
      onUpdate: (tween) => {
        const far = tween.getValue() ?? 0;
        lid.setPosition(at(240 * LID.x - far * LID.drift), at(360 * LID.y - far * LID.hop + far * far * LID.fall)).setAngle(PEEL.most - far * LID.spin);
      },
      onComplete: () => lid.destroy(),
    });
    const box = new Phaser.GameObjects.Container(this);
    this.stage.addAt(box, 0);
    const glow = new Phaser.GameObjects.Container(this, WIDTH / 2, mouth);
    box.add(glow);
    const quad = (frame: string, left: boolean, down = false, size = PX) => {
      const made = new Phaser.GameObjects.Image(this, 0, 0, SHOW, frame)
        .setOrigin(left ? 1 : 0, down ? 0 : 1)
        .setFlip(left, down)
        .setScale(size)
        .setBlendMode(ADD)
        .setAlpha(0);
      glow.add(made);
      return made;
    };
    const bloom = BLOOM.sizes.flatMap((size) => [quad("bloom", false, false, size), quad("bloom", true, false, size), quad("bloom", false, true, size), quad("bloom", true, true, size)]);
    const fans = [
      [quad("fan_0", false), quad("fan_1", true)],
      [quad("fan_1", false), quad("fan_0", true)],
    ];
    const rows = Math.ceil(HEIGHT / at(BEAM.h)) + 1;
    const pillar = PILLAR.map((layer) => {
      const piece = (frame: string) =>
        this.image(frame, 0, 0, box)
          .setX(layer.left)
          .setScale(layer.size, PX)
          .setAlpha(layer.alpha)
          .setBlendMode(layer.add ? ADD : Phaser.BlendModes.NORMAL)
          .setVisible(false);
      return { ...layer, scroll: 0, tiles: Array.from({ length: rows }, () => piece(layer.body)), head: piece(layer.tip).setFlipY(true), foot: piece(layer.tip) };
    });
    const front = new Phaser.GameObjects.Container(this);
    this.stage.add(front);
    this.pop("ring", MOUTH.x - RING.x, MOUTH.y - RING.y, front);
    this.pop("flare", MOUTH.x - FLARE.x, MOUTH.y - FLARE.y, front);
    const streaks = [false, true].map((left) =>
      this.image("glint", MOUTH.x, MOUTH.y - (GLINT.tall - 1) / 2, front)
        .setOrigin(left ? 1 : 0, 0)
        .setFlipX(left)
        .setCrop(0, 0, 0, GLINT.tall),
    );
    this.tweens.addCounter({
      from: 0,
      to: GLINT.wide,
      duration: GLINT.open,
      onUpdate: (tween) => {
        const wide = Math.round(tween.getValue() ?? 0);
        streaks[0].setCrop(0, 0, wide, GLINT.tall);
        streaks[1].setCrop(GLINT.wide - wide, 0, wide, GLINT.tall);
      },
    });
    this.tweens.add({ targets: streaks, alpha: 0, delay: GLINT.open + GLINT.hold, duration: GLINT.fade });
    for (let n = 0; n < BURST.motes; n += 1) {
      const lean = Phaser.Math.FloatBetween(-BURST.lean, BURST.lean);
      const speed = Phaser.Math.Between(BURST.slow, BURST.fast);
      this.fling(front, WIDTH / 2 + at(Phaser.Math.Between(-BURST.wide, BURST.wide)), mouth, Math.sin(lean) * speed, -Math.cos(lean) * speed, BURST.pull, Phaser.Math.Between(BURST.life / 2, BURST.life));
    }
    let beat = 0;
    const rays = this.time.addEvent({
      delay: DUST.every,
      loop: true,
      callback: () => {
        const { light } = this;
        if (!light) return;
        beat += 1;
        const floor = Math.min(light.bottom, HEIGHT);
        this.fling(box, WIDTH / 2 + at(Phaser.Math.Between(-DUST.spread, DUST.spread)), floor, Phaser.Math.Between(-40, 40), -Phaser.Math.Between(DUST.slow, DUST.fast), 0, DUST.life);
        if (beat % 2 === 0)
          this.fling(box, WIDTH / 2 + side() * at(Phaser.Math.Between(DUST.near, DUST.far)), floor - at(Phaser.Math.Between(0, DUST.tall)), Phaser.Math.Between(-30, 30), -Phaser.Math.Between(DUST.drift / 2, DUST.drift), -DUST.lift, DUST.life * 1.4);
        if (beat % 4 === 0) this.pop("twinkle", MOUTH.x + side() * Phaser.Math.Between(SPARK.near, SPARK.far) - 7, Math.round(Phaser.Math.Between(Math.max(0, light.top), floor) / PX) - 7, box);
      },
    });
    const light: Light = { top: mouth, bottom: mouth, loose: false, rays, glow };
    this.light = light;
    this.ticks.add((delta) => {
      const tall = at(BEAM.h);
      const top = Math.round(light.top / PX) * PX;
      const bottom = Math.round(light.bottom / PX) * PX;
      for (const layer of pillar) {
        const end = bottom + at(layer.lower);
        const footed = layer.held || light.loose;
        const low = footed ? end - at(layer.tall) : end;
        const start = top - at(layer.lower);
        const high = layer.held ? 0 : start + at(layer.tall);
        const headed = !layer.held && high > 0;
        if (footed) layer.scroll = Phaser.Math.Wrap(-low, 0, tall);
        else if (headed) layer.scroll = Phaser.Math.Wrap(-high, 0, tall);
        else layer.scroll = (layer.scroll + delta * layer.speed) % tall;
        const shift = Math.floor(layer.scroll / PX) * PX;
        layer.tiles.forEach((tile, i) => {
          const y = i * tall - shift;
          const from = Math.max(y, high);
          const to = Math.min(y + tall, low);
          tile.setY(y).setVisible(to > from);
          if (to > from) tile.setCrop(0, (from - y) / PX, layer.wide, (to - from) / PX);
        });
        layer.head.setY(start).setVisible(headed);
        layer.foot.setY(low).setVisible(footed && low < HEIGHT && end > 0);
      }
    });
    let clock = 0;
    this.ticks.add((delta) => {
      clock += delta;
      const rise = Math.min(1, clock / FAN.rise);
      const sway = (Math.sin(clock / FAN.beat) + 1) / 2;
      const pulse = 0.82 + 0.18 * Math.sin(clock / BLOOM.beat);
      for (const fan of fans[0]) fan.setAlpha(FAN.alpha * rise * (0.25 + 0.75 * sway));
      for (const fan of fans[1]) fan.setAlpha(FAN.alpha * rise * (1 - 0.75 * sway));
      for (const part of bloom) part.setAlpha(BLOOM.alpha * rise * pulse);
      if (shine.active) shine.setAlpha(SHINE.alpha * rise * pulse);
    });
    const follow = () => {
      light.bottom = mouth + hand.y;
      glow.setY(light.bottom);
      front.setY(hand.y);
    };
    void this.move({ targets: light, top: -at(TIP), duration: BEAM.grow, ease: "Quad.easeOut" });
    void this.move({ targets: hand, y: at(BURST.recoil), duration: BURST.settle, ease: "Back.easeOut", onUpdate: follow });
    await this.wait(BEAM.hold);
    const rush = this.time.addEvent({
      delay: RUSH.every,
      loop: true,
      callback: () => {
        const stretch = Phaser.Math.Between(RUSH.short, RUSH.long);
        const streak = this.image("ray", MOUTH.x + side() * Phaser.Math.Between(RUSH.gap, MOUTH.x), -RUSH.tall * stretch, box)
          .setScale(PX, PX * stretch)
          .setBlendMode(ADD)
          .setAlpha(RUSH.alpha);
        this.tweens.add({ targets: streak, y: HEIGHT, duration: RUSH.ms, onComplete: () => streak.destroy() });
      },
    });
    await this.move({ targets: hand, y: at(BEAM.drop), duration: BEAM.pan, ease: "Quad.easeIn", onUpdate: follow });
    rush.remove();
    hand.destroy();
    front.destroy();
  }

  private dawn() {
    const halves = [false, true].map((left) => {
      const half = new Phaser.GameObjects.Sprite(this, WIDTH / 2, at(HALO.y), SHOW)
        .setOrigin(left ? 1 : 0, 0)
        .setFlipX(left)
        .setScale(PX)
        .setBlendMode(ADD);
      this.far.add(half);
      return half.play(`${SHOW}:halo`);
    });
    this.tweens.add({ targets: halves, alpha: HALO.rest, delay: HALO.hold, duration: HALO.fade });
    const shafts = SHAFTS.map(({ x, kind, left }) => {
      const shaft = new Phaser.GameObjects.Image(this, WIDTH / 2 + at(x), 0, SHOW, `shaft_${kind}`)
        .setOrigin(left ? 1 : 0, 0)
        .setFlipX(left)
        .setScale(PX, PX * SHAFT.stretch)
        .setBlendMode(ADD)
        .setAlpha(0);
      this.far.add(shaft);
      return shaft;
    });
    let clock = 0;
    this.ticks.add((delta) => {
      clock += delta;
      const rise = Math.min(1, clock / SHAFT.rise);
      shafts.forEach((shaft, n) => shaft.setAlpha(SHAFT.alpha * rise * (0.55 + 0.45 * Math.sin(clock / SHAFT.beat + n * 1.7))));
    });
    this.time.addEvent({
      delay: GLITTER.every,
      loop: true,
      callback: () => {
        this.pop("twinkle", MOUTH.x + Phaser.Math.Between(-GLITTER.wide, GLITTER.wide) - 7, Phaser.Math.Between(0, GLITTER.tall) - 7, this.far);
        this.fling(this.far, WIDTH / 2 + at(Phaser.Math.Between(-GLITTER.wide, GLITTER.wide)), at(Phaser.Math.Between(6, GLITTER.tall)), Phaser.Math.Between(-30, 30), Phaser.Math.Between(GLITTER.slow, GLITTER.fast), GLITTER.pull, GLITTER.life);
      },
    });
  }

  private async rain(count: number) {
    const { light } = this;
    if (light) {
      light.rays.remove();
      light.glow.setVisible(false);
      light.loose = true;
      light.bottom = Math.min(light.bottom, HEIGHT + at(TIP));
      await this.move({ targets: light, bottom: -at(BEAM.past), duration: BEAM.leave, ease: "Quad.easeIn" });
    }
    this.clear(true);
    this.flash(200);
    this.dawn();
    const lateOf = (n: number) => ((n * 5) % count) * SHEET.late;
    const sheets = Array.from({ length: count }, (_, n) => {
      this.time.delayedCall(lateOf(n) + HUSH.early, () => this.hit("fall", (((n * 7919) % 13) - 6) * TUNE.fall));
      const trail = new Phaser.GameObjects.Container(this);
      for (const { stretch, alpha } of WAKE)
        trail.add(
          new Phaser.GameObjects.Image(this, 0, 0, SHOW, "wake")
            .setOrigin(0.5, 1)
            .setScale(PX, PX * stretch)
            .setBlendMode(ADD)
            .setAlpha(alpha),
        );
      this.far.add(trail);
      const sheet = this.sprite("sheet_fall", 0, SHEET.top);
      sheet.play({ key: `${SHOW}:sheet_fall`, startFrame: n % 8 });
      return { sheet, trail };
    });
    await new Promise<void>((done) => {
      let now = 0;
      const fall: Tick = (delta) => {
        now += delta;
        let left = 0;
        sheets.forEach(({ sheet, trail }, n) => {
          const middle = count === 1 ? 0.5 : 0.14 + (0.72 * n) / (count - 1);
          const speed = SHEET.speed + (((n * 7919) % 13) / 13) * SHEET.extra;
          const y = at(Math.round((now - lateOf(n)) * speed) + SHEET.top);
          const x = Math.round(WIDTH * middle + at(Math.round(Math.sin(now / 260 + n * 1.9) * SHEET.sway) - 22));
          sheet.setPosition(x, y);
          trail.setPosition(x + at(22), y + at(22));
          if (y - at(LONG) < HEIGHT) left += 1;
        });
        if (left) return;
        this.ticks.delete(fall);
        done();
      };
      this.ticks.add(fall);
    });
  }

  private async finale(recruit: Recruit) {
    this.clear();
    const probe = fold(text(this, introOf(recruit), { size: WORDS.size, bold: true, width: WORDS.width }), 3);
    const lines = probe.getWrappedText();
    probe.destroy();
    const top = Math.round((HEIGHT - lines.length * WORDS.line) / 2);
    const glint = (x: number, y: number) => {
      const made = new Phaser.GameObjects.Sprite(this, x, y, SHOW).setScale(PX);
      this.stage.add(made);
      made.once(Phaser.Animations.Events.ANIMATION_COMPLETE, () => made.destroy());
      made.play(`${SHOW}:twinkle`);
    };
    for (const [i, words] of lines.entries()) {
      const line = text(this, words, { size: WORDS.size, bold: true, color: CREAM });
      line.setPosition(Math.round((WIDTH - line.width) / 2), top + i * WORDS.line).setCrop(0, 0, 0, line.height);
      this.stage.add(line);
      this.hit("chime", i * TUNE.line);
      const shown = { wide: 0 };
      const sparks = this.time.addEvent({
        delay: 40,
        loop: true,
        callback: () => glint(line.x + shown.wide, line.y + Phaser.Math.Between(6, line.height - 6)),
      });
      await this.move({
        targets: shown,
        wide: line.width,
        duration: Math.max(WORDS.least, line.width / WORDS.speed),
        onUpdate: () => line.setCrop(0, 0, shown.wide, line.height),
      });
      line.setCrop();
      sparks.remove();
    }
    const stars = this.time.addEvent({
      delay: 90,
      loop: true,
      callback: () => glint(Phaser.Math.Between(WIDTH / 2 - WORDS.width / 2, WIDTH / 2 + WORDS.width / 2), top + Phaser.Math.Between(-30, lines.length * WORDS.line + 30)),
    });
    await this.wait(WORDS.hold);
    stars.remove();
    this.clear();
    const face = likeness(this, recruit.photo_url);
    this.stage.add(face);
    for (const [i, { zoom, x, y, dx, dy }] of SHOTS.entries()) {
      const left = Phaser.Math.Clamp(WIDTH / 2 - FACE.w * x * zoom, WIDTH - FACE.w * zoom + SHOT.drift, -SHOT.drift);
      const up = Phaser.Math.Clamp(HEIGHT / 2 - FACE.h * y * zoom, HEIGHT - FACE.h * zoom + SHOT.drift, -SHOT.drift);
      face.setScale(PX * zoom).setPosition(left - dx * SHOT.drift, up - dy * SHOT.drift);
      this.flash(70);
      this.hit("cut", TUNE.cut[i]);
      await this.move({ targets: face, x: left + dx * SHOT.drift, y: up + dy * SHOT.drift, duration: SHOT.ms });
    }
  }

  private async land() {
    this.clear();
    const cone = this.image("cone", SPOT.x, 0, this.far).setBlendMode(ADD).setAlpha(0);
    const spot = this.image("spot", SPOT.x, SPOT.y, this.far).setAlpha(0);
    void this.move({ targets: cone, alpha: SPOT.cone, duration: 140 });
    void this.move({ targets: spot, alpha: 1, duration: 140 });
    this.hit("spot");
    const page = this.sprite("page_fall", FLOOR.x, FLOOR.from);
    await this.move({ targets: page, y: at(FLOOR.y), duration: FLOOR.ms, ease: (progress: number) => progress ** 1.6 });
    page.play(`${SHOW}:page_land`);
    this.hit("land");
    await this.wait(FLOOR.rest);
  }

  private async reveal(recruit: Recruit, hint: string) {
    this.clear();
    const sheet = new Dossier(this, recruit, this.scout.desk, hint);
    void this.faces.get(recruit.user_id)?.then((key) => {
      if (key && sheet.scene) sheet.wear(key);
    });
    this.stage.add(sheet.setScale(SLAM.from).setPosition((WIDTH - WIDTH * SLAM.from) / 2, (HEIGHT - HEIGHT * SLAM.from) / 2));
    this.flash(SLAM.flash);
    await this.move({ targets: sheet, scale: 1, x: 0, y: 0, duration: SLAM.ms, ease: "Cubic.easeIn" });
    this.cameras.main.shake(SLAM.shake, SLAM.power);
    this.hit("slam");
    const { talk } = sheet;
    const rest = talk.y;
    let letters = 0;
    sheet.speak(() => {
      letters += 1;
      if (letters % 2) this.hit("blip", Phaser.Math.Between(-TUNE.blip, TUNE.blip));
    });
    talk.setY(rest + SLAM.rise).setAlpha(0);
    this.tweens.add({ targets: talk, y: rest, alpha: 1, duration: SLAM.talk, ease: "Back.easeOut" });
    await this.wait(SLAM.guard);
    await new Promise<void>((done) => {
      const tap = () => {
        if (sheet.hush()) return;
        this.cover.off("pointerup", tap);
        this.hit("turn");
        done();
      };
      this.cover.on("pointerup", tap);
    });
  }
}
