import * as Phaser from "phaser";
import { NATURAL, readHex } from "../character/dye";
import type { Look } from "../character/look";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { text } from "../ui/flow";
import { openPicker } from "../ui/picker";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import type { WindowScene } from "../ui/window";

export class DyeRow {
  private natural: Button | null = null;
  private swatch: Phaser.GameObjects.Rectangle | null = null;
  private code: Field | null = null;

  constructor(
    private readonly shell: WindowScene,
    private readonly look: () => Look,
    private readonly tint: (color: string | null) => void,
  ) {}

  draw(box: Phaser.GameObjects.Container, x: number, y: number) {
    const { shell } = this;
    const label = text(shell, "머리색").setPosition(x, y + 13);
    const left = x + label.width + 15;
    const frame = new Skin(shell, "field", 84, 57).setPosition(left, y);
    this.swatch = new Phaser.GameObjects.Rectangle(shell, left + 9, y + 9, 66, 39, 0).setOrigin(0);
    onTap(frame, () => {
      const { hair, hair_color } = this.look();
      if (hair) openPicker(shell, { x: left, y, below: 63 }, hair_color ?? NATURAL, (color) => this.tint(color));
    });
    this.code = new Field(shell, {
      width: 162,
      max: 7,
      onChange: (words) => {
        const color = readHex(words);
        this.code!.setWrong(!color);
        if (color && words.length > 5) this.tint(color);
      },
      onEnter: () => this.code!.close(),
      onDone: (words) => {
        const color = readHex(words);
        if (!color) shell.say("머리색은 #ff8ad1처럼 적어 주세요.");
        else if (color !== (this.look().hair_color ?? NATURAL)) this.tint(color);
        this.spell();
      },
    });
    this.natural = new Button(shell, "원래 색", () => this.tint(null));
    box.add([label, frame, this.swatch, this.code.setPosition(left + 96, y), this.natural.setPosition(left + 270, y + 1)]);
    return y + 57;
  }

  clear() {
    this.natural = this.swatch = this.code = null;
  }

  reflect() {
    const { hair, hair_color } = this.look();
    this.swatch?.setFillStyle(parseInt((hair_color ?? NATURAL).slice(1), 16)).setAlpha(hair ? 1 : 0.4);
    this.natural?.setOff(!hair || !hair_color);
    this.spell();
  }

  private spell() {
    if (!this.code || this.code.isOpen) return;
    this.code.setValue(this.look().hair_color ?? NATURAL).setWrong(false);
  }
}
