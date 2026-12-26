import * as Phaser from "phaser";
import { HAIR, PAINT, readHex, SKIN } from "../character/dye";
import { dyedSkin, type Look } from "../character/look";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { text } from "../ui/flow";
import { openPicker } from "../ui/picker";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import { SIZE, SOFT } from "../ui/theme";
import type { WindowScene } from "../ui/window";

interface Tone {
  name: string;
  color: string;
}

export interface Dye {
  title: string;
  natural: string;
  color: () => string | null;
  tint: (color: string | null) => void;
  isOff?: () => boolean;
  tones?: Tone[];
}

const CHIP = 45;
const SKIN_TONES: Tone[] = [
  { name: "아주 밝은 피부", color: "#f6dccb" },
  { name: "밝은 피부", color: "#edc19f" },
  { name: "살구빛 피부", color: SKIN.natural },
  { name: "구릿빛 피부", color: "#c08a5e" },
  { name: "갈색 피부", color: "#94603d" },
  { name: "짙은 갈색 피부", color: "#5f3b27" },
];

export const hairDye = (look: () => Look, tint: (color: string | null) => void): Dye => ({
  title: "머리색",
  natural: HAIR.natural,
  color: () => look().hair_color,
  tint,
  isOff: () => !look().hair,
});

export const carDye = (look: () => Look, tint: (color: string | null) => void): Dye => ({
  title: "차 색",
  natural: PAINT.natural,
  color: () => look().vehicle_color,
  tint,
  isOff: () => !look().riding,
});

export const skinDye = (look: () => Look, tint: (color: string) => void): Dye => ({
  title: "피부색",
  natural: SKIN.natural,
  color: () => dyedSkin(look()),
  tint: (color) => tint(color ?? SKIN.natural),
  tones: SKIN_TONES,
});

export class DyeRow {
  private natural: Button | null = null;
  private swatch: Phaser.GameObjects.Rectangle | null = null;
  private code: Field | null = null;
  private chips: ((hovered: boolean) => void)[] = [];

  constructor(
    private readonly shell: WindowScene,
    private readonly dye: Dye,
  ) {}

  draw(box: Phaser.GameObjects.Container, x: number, y: number) {
    const { shell, dye } = this;
    const label = text(shell, dye.title).setPosition(x, y + 13);
    const left = x + label.width + 15;
    const frame = new Skin(shell, "field", 84, 57).setPosition(left, y);
    this.swatch = new Phaser.GameObjects.Rectangle(shell, left + 9, y + 9, 66, 39, 0).setOrigin(0);
    const pick = () => {
      if (!dye.isOff?.()) openPicker(shell, { x: left, y, below: 63 }, this.shown, (color) => dye.tint(color));
    };
    onTap(frame, pick, () => (dye.isOff?.() ? null : "ui_pick"));
    this.code = new Field(shell, {
      width: 162,
      max: 7,
      onChange: (words) => {
        const color = readHex(words);
        this.code!.setWrong(!color);
        if (color && words.length > 5) dye.tint(color);
      },
      onEnter: () => this.code!.close(),
      onDone: (words) => {
        const color = readHex(words);
        if (!color) shell.say(`${dye.title}은 #ff8ad1처럼 적어 주세요.`);
        else if (color !== this.shown) dye.tint(color);
        this.spell();
      },
    });
    box.add([label, frame, this.swatch, this.code.setPosition(left + 96, y)]);
    this.natural = dye.tones ? null : new Button(shell, "원래 색", () => dye.tint(null)).setPosition(left + 270, y + 1);
    if (this.natural) box.add(this.natural);
    this.chips = (dye.tones ?? []).map((tone, i) => this.drawChip(box, tone, left + 270 + i * (CHIP + 6), y + 6));
    return y + 57;
  }

  private drawChip(box: Phaser.GameObjects.Container, { name, color }: Tone, x: number, y: number) {
    const { shell, dye } = this;
    const skin = new Skin(shell, "slot", CHIP, CHIP).setPosition(x, y);
    const paint = new Phaser.GameObjects.Rectangle(shell, x + 9, y + 9, CHIP - 18, CHIP - 18, parseInt(color.slice(1), 16)).setOrigin(0);
    const shade = (hovered: boolean) => skin.dress(color === this.shown ? "slot_on" : hovered ? "slot_hover" : "slot");
    onTap(skin, () => dye.tint(color));
    skin.on("pointerover", () => {
      shade(true);
      shell.tip(skin, (words) => {
        words.text(name, { bold: true });
        words.text(color, { size: SIZE.small, color: SOFT }, 3);
      });
    });
    skin.on("pointerout", () => {
      shade(false);
      shell.tip(null);
    });
    box.add([skin, paint]);
    return shade;
  }

  clear() {
    this.natural = this.swatch = this.code = null;
    this.chips = [];
  }

  reflect() {
    const isOff = this.dye.isOff?.() ?? false;
    this.swatch?.setFillStyle(parseInt(this.shown.slice(1), 16)).setAlpha(isOff ? 0.4 : 1);
    this.natural?.setOff(isOff || !this.dye.color());
    this.chips.forEach((shade) => shade(false));
    this.spell();
  }

  private get shown() {
    return this.dye.color() ?? this.dye.natural;
  }

  private spell() {
    if (!this.code || this.code.isOpen) return;
    this.code.setValue(this.shown).setWrong(false);
  }
}
