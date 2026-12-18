import * as Phaser from "phaser";
import { PX, WIDTH } from "../size";
import { closeField, openedField } from "../ui/field";
import { icon, text } from "../ui/flow";
import type { PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import { ACCENT, ceil3 } from "../ui/theme";
import type { WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { ABOUT, LINES, type Step } from "./script";
import { Onboarding } from "./steps";

const NPC = { scale: 7, width: 64, height: 72, footX: 32, footY: 55, tall: 44 };
const MIDDLE = { x: WIDTH / 2, y: 780, wide: 720 };
const SIDE = { x: 210, y: 810, wide: 372 };
const PAD = { x: 30, y: 24 };
const GAP = 24;
const TYPE = 28;
const POINT = { row: 33, gap: 9, bob: 9, beat: 420 };

export class OnboardingScene extends Phaser.Scene {
  private npc!: Phaser.GameObjects.Image;
  private bubble!: Phaser.GameObjects.Container;
  private words!: Phaser.GameObjects.Text;
  private mark!: Phaser.GameObjects.Container;
  private typing?: Phaser.Time.TimerEvent;
  private bob?: Phaser.Tweens.Tween;
  private spot = SIDE;
  private whole = "";
  private isGreeting = false;
  private waiting: string[] = [];
  private readonly heard = new WeakSet<KeyboardEvent>();

  constructor(
    private readonly world: World,
    private readonly saved: () => void,
  ) {
    super("onboarding");
  }

  create({ step }: { step: Step }) {
    this.npc = this.add
      .image(0, 0, "hall", "receptionist")
      .setOrigin(NPC.footX / NPC.width, NPC.footY / NPC.height)
      .setScale(NPC.scale);
    this.bubble = this.add.container();
    this.input.keyboard!.on("keydown", (event: KeyboardEvent) => this.press(event));
    this.input.on("pointerdown", () => this.advance());
    this.isGreeting = step === "intro";
    if (!this.isGreeting) return this.ask(step);
    this.stand(MIDDLE);
    this.waiting = [ABOUT];
    this.say(LINES.intro);
  }

  private stand(spot: typeof SIDE) {
    this.spot = spot;
    this.npc.setPosition(spot.x, spot.y);
  }

  private ask(step: Step) {
    this.isGreeting = false;
    this.typing?.remove();
    this.bob?.remove();
    this.bubble.removeAll(true);
    this.stand(SIDE);
    const app = new Onboarding(this.world, { say: (words) => this.say(words), saved: this.saved, leave: () => this.leave() }, step);
    (this.scene.get("window") as WindowScene).start(this, app);
  }

  private advance() {
    if (!this.isGreeting) return;
    if (this.words.text !== this.whole) return this.reveal();
    const next = this.waiting.shift();
    if (next) return this.say(next);
    this.ask("github");
  }

  private say(words: string) {
    const { x, y, wide } = this.spot;
    this.typing?.remove();
    this.bob?.remove();
    this.bubble.removeAll(true);
    this.words = text(this, "", { width: wide - PAD.x * 2 });
    this.whole = this.words.getWrappedText(words).join("\n");
    this.words.setText(this.whole);
    const tall = ceil3(this.words.height + PAD.y * 2 + (this.isGreeting ? POINT.row : 0));
    const left = Math.round(x - wide / 2);
    const top = y - NPC.tall * NPC.scale - GAP - tall;
    const skin = new Skin(this, "bubble", wide, tall).setPosition(left, top);
    const tail = icon(this, "bubble_tail", PX).setOrigin(0.5, 0).setPosition(x, top + tall - 3);
    this.words.setPosition(left + PAD.x, top + PAD.y);
    const arrow = icon(this, "drop", PX * 3).setOrigin(1, 0.5);
    const click = text(this, "Click!", { bold: true, color: ACCENT }).setOrigin(1, 0.5).setX(-arrow.displayWidth - POINT.gap);
    this.mark = this.add.container(left + wide - PAD.x, top + tall - PAD.y - POINT.bob / 2, [click, arrow]).setVisible(false);
    this.bubble.add([skin, tail, this.words, this.mark]);
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return this.reveal();
    if (this.isGreeting) this.bob = this.tweens.add({ targets: this.mark, y: `+=${POINT.bob}`, duration: POINT.beat, ease: "Sine.easeInOut", yoyo: true, repeat: -1 });
    let shown = 0;
    this.words.setText("");
    this.typing = this.time.addEvent({
      delay: TYPE,
      repeat: this.whole.length - 1,
      callback: () => {
        this.words.setText(this.whole.slice(0, ++shown));
        if (shown === this.whole.length) this.reveal();
      },
    });
  }

  private reveal() {
    this.typing?.remove();
    this.words.setText(this.whole);
    this.mark.setVisible(this.isGreeting);
  }

  private press(event: KeyboardEvent) {
    if (this.heard.has(event)) return;
    this.heard.add(event);
    if (event.isComposing || event.keyCode === 229) return;
    const { keys } = this.world;
    if (this.isGreeting) {
      if (event.repeat || !keys.is("send", event.code)) return;
      event.preventDefault();
      return this.advance();
    }
    const closing = keys.is("close", event.code);
    const field = openedField();
    if (field) {
      if (closing) closeField();
      if (closing || (keys.is("send", event.code) && field.enter())) event.preventDefault();
      return;
    }
    const popup = this.scene.get("popup") as PopupScene;
    if (!closing || !popup.isOpen) return;
    event.preventDefault();
    popup.close();
  }

  private leave() {
    (this.scene.get("window") as WindowScene).close();
    this.scene.launch("hud");
    this.scene.start("hall");
  }
}
