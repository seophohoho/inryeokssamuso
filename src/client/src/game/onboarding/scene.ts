import * as Phaser from "phaser";
import { PX } from "../size";
import { closeField, openedField } from "../ui/field";
import { icon, text } from "../ui/flow";
import type { PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import type { WindowScene } from "../ui/window";
import type { World } from "../world/world";
import type { Step } from "./script";
import { Onboarding } from "./steps";

const HEAD = { x: 21, y: 11, w: 23, h: 24, scale: 5 };
const FACE = { x: 420, y: 9 };
const BUBBLE = { x: 558, y: 15, w: 942, h: 108 };
const PAD = 30;
const TYPE = 28;

export class OnboardingScene extends Phaser.Scene {
  private words!: Phaser.GameObjects.Text;
  private typing?: Phaser.Time.TimerEvent;
  private readonly heard = new WeakSet<KeyboardEvent>();

  constructor(
    private readonly world: World,
    private readonly saved: () => void,
  ) {
    super("onboarding");
  }

  create({ step }: { step: Step }) {
    this.drawFace();
    this.drawBubble();
    this.input.keyboard!.on("keydown", (event: KeyboardEvent) => this.press(event));
    const app = new Onboarding(this.world, { say: (words) => this.say(words), saved: this.saved, leave: () => this.leave() }, step);
    (this.scene.get("window") as WindowScene).start(this, app);
  }

  private drawFace() {
    const { x, y, w, h, scale } = HEAD;
    this.add
      .image(FACE.x - x * scale, FACE.y - y * scale, "hall", "receptionist")
      .setOrigin(0)
      .setScale(scale)
      .setCrop(x, y, w, h);
  }

  private drawBubble() {
    const { x, y, w, h } = BUBBLE;
    this.add.existing(new Skin(this, "bubble", w, h).setPosition(x, y));
    this.add.existing(icon(this, "bubble_tail", PX).setOrigin(0.5).setAngle(90).setPosition(x - 3, y + h / 2));
    this.words = this.add.existing(text(this, "", { width: w - PAD * 2 }));
  }

  private say(words: string) {
    const { x, y, h } = BUBBLE;
    const lines = this.words.getWrappedText(words).join("\n");
    this.words.setText(lines);
    this.words.setPosition(x + PAD, Math.round(y + (h - this.words.height) / 2));
    this.typing?.remove();
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let shown = 0;
    this.words.setText("");
    this.typing = this.time.addEvent({
      delay: TYPE,
      repeat: lines.length - 1,
      callback: () => this.words.setText(lines.slice(0, ++shown)),
    });
  }

  private press(event: KeyboardEvent) {
    if (this.heard.has(event)) return;
    this.heard.add(event);
    if (event.isComposing || event.keyCode === 229) return;
    const { keys } = this.world;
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
