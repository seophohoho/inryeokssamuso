import type * as Phaser from "phaser";
import type { ClosetFile } from "../character/closet";
import { Speaker } from "../sounds";
import { fading, nearest, type Rider } from "./engines";
import type { Options } from "./options";

const TAKES = 4;
const WOBBLE = 40;

export class Hooves {
  private readonly speaker: Speaker;
  private readonly takes: number[] = [];

  constructor(
    private readonly scene: Phaser.Scene,
    options: Options,
    private readonly closet: ClosetFile,
  ) {
    this.speaker = new Speaker(scene, options);
  }

  update(riders: Rider[]) {
    if (this.scene.sound.locked) return;
    for (const { far, hoof } of nearest(riders.filter(({ vehicle, moving }) => moving && this.isShod(vehicle)))) {
      if (hoof !== null) this.speaker.clop(hoof * TAKES + this.pick(hoof), (Math.random() * 2 - 1) * WOBBLE, fading(far));
    }
  }

  private pick(hoof: number) {
    const last = this.takes[hoof] ?? 0;
    this.takes[hoof] = (last + 1 + Math.floor(Math.random() * (TAKES - 1))) % TAKES;
    return this.takes[hoof];
  }

  private isShod(vehicle: string | null) {
    return !!this.closet.items.vehicle.find(({ name }) => name === vehicle)?.hooves.length;
  }
}
