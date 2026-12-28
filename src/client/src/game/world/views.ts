import type * as Phaser from "phaser";
import type { TimeOfDay } from "@/shared/timeOfDay";
import { bright } from "./tint";

const TURN = 8000;

const LIFT = 1e-5;

export interface Pane {
  picture: Phaser.GameObjects.Image;
  views: Partial<Record<string, Phaser.GameObjects.Image>>;
}

export class Views {
  private from: TimeOfDay;
  private to: TimeOfDay;
  private at = 1;

  constructor(
    scene: Phaser.Scene,
    private readonly panes: Pane[],
    time: TimeOfDay,
  ) {
    this.from = this.to = time;
    for (const image of panes.flatMap(({ views }) => Object.values(views))) image?.setBlendMode(bright(scene));
    this.show();
  }

  update(time: TimeOfDay, ms: number) {
    if (time !== this.to) {
      this.from = this.to;
      this.to = time;
      this.at = 0;
    }
    this.at = Math.min(1, this.at + ms / TURN);
    this.show();
  }

  private show() {
    const { from, to, at } = this;
    for (const { picture, views } of this.panes) {
      for (const [time, image] of Object.entries(views)) {
        if (!image) continue;
        const alpha = time === to ? at : time === from && at < 1 ? (views[to] ? 1 : 1 - at) : 0;
        const depth = picture.depth + LIFT * (time === to ? 2 : 1);
        image.setAlpha(alpha * picture.alpha).setVisible(alpha > 0);
        if (image.depth !== depth) image.setDepth(depth);
      }
    }
  }
}
