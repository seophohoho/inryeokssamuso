import * as Phaser from "phaser";

export function createGame(parent: HTMLElement): Phaser.Game {
  return new Phaser.Game({ type: Phaser.AUTO, parent, scene: [] });
}
