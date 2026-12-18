import * as Phaser from "phaser";
import { clip, icon, text } from "./flow";
import { openMenu, type Option } from "./popup";
import { Skin } from "./skin";
import { onTap } from "./tap";
import { INK, SIZE, ceil3 } from "./theme";

type Place = (node: Phaser.GameObjects.Container) => { x: number; y: number };

const FRAME = 54;
const MOST = 330;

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
