import type * as Phaser from "phaser";
import { CRICKETS, humOf, Speaker, type Hum } from "../sounds";
import { levelOf, type Options } from "./options";

export class Crickets {
  private readonly speaker: Speaker;
  private song: Hum | null = null;
  private asked = false;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly options: Options,
  ) {
    this.speaker = new Speaker(scene, options);
  }

  update(night: number) {
    const level = levelOf(this.options, "sound") * night;
    if (!level) return this.stop();
    if (!this.asked) this.speaker.load(CRICKETS);
    this.asked = true;
    this.song ??= humOf(this.scene);
    this.song?.turn(level);
  }

  stop() {
    this.song?.stop();
    this.song = null;
  }
}
