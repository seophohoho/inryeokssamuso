import * as Phaser from "phaser";
import { clip, icon, text } from "./flow";
import { openMenu, type Option } from "./popup";
import { Skin } from "./skin";
import { onTap } from "./tap";
import { BLUE, INK, SEAM, SIZE, ceil3 } from "./theme";

type Place = (node: Phaser.GameObjects.Container) => { x: number; y: number };

const FRAME = 54;
const MOST = 330;
const RAIL = { w: 510, h: 18, y: 12 };
const GRIP = { w: 30, h: 42 };
const NOTCH = { y: 51, w: 3, h: 9 };

export const TAG_TALL = 36;

export class Select extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, place: Place, options: Option[], value: string, done: (value: string) => void, { width, title }: { width?: number; title?: string } = {}) {
    super(scene);
    const label = text(scene, title ?? options.find(([key]) => key === value)?.[1] ?? "");
    const wide = ceil3(width ?? Math.min(label.width + FRAME, MOST));
    const tall = 57;
    const skin = new Skin(scene, "field", wide, tall);
    clip(label, wide - FRAME);
    label.setPosition(14, Math.round((tall - label.height) / 2));
    const drop = icon(scene, "drop");
    drop.setPosition(wide - 15 - drop.displayWidth, Math.round((tall - drop.displayHeight) / 2));
    this.add([skin, label, drop]).setSize(wide, tall);
    skin.on("pointerover", () => skin.dress("field_focus"));
    skin.on("pointerout", () => skin.dress("field"));
    onTap(skin, () => openMenu(scene, { ...place(this), width: wide, below: tall }, options, value, done));
  }
}

export class Toggle extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, words: string, checked: boolean, done: (checked: boolean) => void, color: string = INK) {
    super(scene);
    const skin = new Skin(scene, "field", 33, 33).setPosition(0, 12);
    const tick = icon(scene, "tick");
    tick.setPosition(Math.round((33 - tick.displayWidth) / 2), 12 + Math.round((33 - tick.displayHeight) / 2)).setVisible(checked);
    const label = text(scene, words, { color });
    label.setPosition(45, Math.round((57 - label.height) / 2));
    const zone = new Phaser.GameObjects.Zone(scene, 0, 0, 45 + label.width, 57).setOrigin(0);
    this.add([skin, tick, label, zone]).setSize(45 + label.width + 6, 57);
    onTap(zone, () => done(!checked));
  }
}

export class Slider extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, place: Place, most: number, value: number, done: (value: number) => void) {
    super(scene);
    const step = (RAIL.w - GRIP.w) / most;
    const rail = new Skin(scene, "field", RAIL.w, RAIL.h).setPosition(0, RAIL.y);
    const fill = new Phaser.GameObjects.Rectangle(scene, 3, RAIL.y + 3, 0, RAIL.h - 6, BLUE).setOrigin(0);
    const notches = Array.from({ length: most + 1 }, (_, i) => new Phaser.GameObjects.Rectangle(scene, Math.round(GRIP.w / 2 + i * step) - 1, NOTCH.y, NOTCH.w, NOTCH.h, SEAM).setOrigin(0));
    const grip = new Skin(scene, "wood", GRIP.w, GRIP.h);
    const label = text(scene, "", { bold: true }).setPosition(RAIL.w + 24, 0);
    const zone = new Phaser.GameObjects.Zone(scene, 0, 0, RAIL.w, NOTCH.y + NOTCH.h).setOrigin(0).setInteractive({ useHandCursor: true });
    this.add([rail, fill, ...notches, grip, label, zone]).setSize(RAIL.w + 72, NOTCH.y + NOTCH.h);
    let isHeld = false;
    let isOver = false;
    const show = () => {
      const x = Math.round(value * step);
      grip.dress(isHeld ? "wood_down" : isOver ? "wood_hover" : "wood").setPosition(x, 0);
      fill.setSize(x, RAIL.h - 6);
      label.setText(String(value)).setY(Math.round((GRIP.h - label.height) / 2));
    };
    const follow = (pointer: Phaser.Input.Pointer) => {
      if (!isHeld) return;
      if (!pointer.isDown) return drop();
      value = Phaser.Math.Clamp(Math.round((pointer.x - place(this).x - GRIP.w / 2) / step), 0, most);
      show();
    };
    const drop = () => {
      if (!isHeld) return;
      isHeld = false;
      show();
      done(value);
    };
    zone.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      isHeld = true;
      follow(pointer);
    });
    for (const [event, over] of [["pointerover", true], ["pointerout", false]] as const) {
      zone.on(event, () => {
        isOver = over;
        show();
      });
    }
    scene.input.on("pointermove", follow).on("pointerup", drop).on("pointerupoutside", drop);
    this.once(Phaser.GameObjects.Events.DESTROY, () => scene.input?.off("pointermove", follow).off("pointerup", drop).off("pointerupoutside", drop));
    show();
  }
}

export class Tag extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, words: string, onErase?: () => void, most = 520) {
    super(scene);
    const label = clip(text(scene, words, { size: SIZE.small }), most);
    const wide = ceil3(label.width + 21 + (onErase ? 30 : 0));
    const tall = TAG_TALL;
    const skin = new Skin(scene, "tag", wide, tall);
    this.add([skin, label.setPosition(10, Math.round((tall - label.height) / 2))]).setSize(wide, tall);
    if (!onErase) return;
    const erase = icon(scene, "erase");
    erase.setPosition(wide - 24, Math.round((tall - erase.displayHeight) / 2));
    const zone = new Phaser.GameObjects.Zone(scene, wide - 36, 0, 36, tall).setOrigin(0);
    this.add([erase, zone]);
    onTap(zone, onErase);
  }
}
