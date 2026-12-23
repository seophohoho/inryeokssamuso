import type * as Phaser from "phaser";
import { assetUrl } from "./assets";
import type { Options } from "./world/options";

const NAMES = [
  "work", "ticket", "drop", "pod", "tick", "spark", "open", "beam", "spin_1", "spin_10",
  "land_blank", "land_common", "land_rare", "land_epic", "land_legendary",
  "fanfare_blank", "fanfare_common", "fanfare_rare", "fanfare_epic", "fanfare_legendary",
] as const;
const STEP = 0.14;

export type SoundName = (typeof NAMES)[number];

const keyOf = (name: SoundName) => `sound:${name}`;

export class Speaker {
  constructor(
    private readonly scene: Phaser.Scene,
    private readonly options: Options,
  ) {}

  load(...names: SoundName[]) {
    const { cache, load } = this.scene;
    if (!names.length && !this.options.sound) return;
    for (const name of names.length ? names : NAMES) if (!cache.audio.exists(keyOf(name))) load.audio(keyOf(name), assetUrl(`sounds/${name}.mp3`));
    load.start();
  }

  play(name: SoundName, detune = 0) {
    const volume = this.options.sound * STEP;
    if (volume && this.scene.cache.audio.exists(keyOf(name))) this.scene.sound.play(keyOf(name), { volume, detune });
  }

  stop(...names: SoundName[]) {
    for (const name of names.length ? names : NAMES) this.scene.sound.removeByKey(keyOf(name));
  }
}
