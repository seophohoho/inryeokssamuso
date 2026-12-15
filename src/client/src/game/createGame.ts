import * as Phaser from "phaser";

type GameSize = { width: number; height: number };

export function createGame(
  parent: HTMLElement,
  scenes: Phaser.Types.Scenes.SceneType[] = [],
  size: GameSize = { width: 960, height: 540 },
): Phaser.Game {
  return new Phaser.Game({
    type: Phaser.AUTO,
    parent,
    width: size.width,
    height: size.height,
    backgroundColor: "#eef1f7",
    scene: scenes,
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_HORIZONTALLY },
  });
}
