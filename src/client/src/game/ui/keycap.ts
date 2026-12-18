import * as Phaser from "phaser";
import { clip, text } from "./flow";
import { Skin } from "./skin";
import { SIZE, ceil3 } from "./theme";


export class Keycap extends Phaser.GameObjects.Container {
  constructor(scene: Phaser.Scene, words: string, { tall = 33, pad = 9, most = 240 }: { tall?: number; pad?: number; most?: number } = {}) {
    super(scene);
    const label = clip(text(scene, words, { size: SIZE.small, bold: true }), most - pad * 2);
    const wide = Math.max(tall + 3, ceil3(label.width + pad * 2));
    label.setPosition(Math.round((wide - label.width) / 2), Math.round((tall - label.height) / 2));
    this.add([new Skin(scene, "key", wide, tall), label]).setSize(wide, tall);
  }
}
