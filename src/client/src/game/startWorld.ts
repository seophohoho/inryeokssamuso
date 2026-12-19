import * as Phaser from "phaser";
import type { Me } from "@shared/types/contracts";
import { BootScene } from "./boot";
import { HudScene } from "./hud/hud";
import { OnboardingScene } from "./onboarding/scene";
import { HEIGHT, WIDTH } from "./size";
import { PopupScene } from "./ui/popup";
import { WindowScene } from "./ui/window";
import { HallScene } from "./world/hall";
import { World } from "./world/world";

export function startWorld(parent: HTMLElement, me: Me, logout: () => void, onboarded: () => void) {
  const world = new World(me, logout);
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent,
    width: WIDTH,
    height: HEIGHT,
    backgroundColor: "#2e2e30",
    banner: false,
    audio: { noAudio: true },
    input: { activePointers: 2 },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene: [new BootScene(world), new OnboardingScene(world, onboarded), new HallScene(world), new HudScene(world), new WindowScene(), new PopupScene()],
  });
  const leave = () => world.study.stop(true);
  window.addEventListener("pagehide", leave);
  return () => {
    window.removeEventListener("pagehide", leave);
    leave();
    game.destroy(true);
  };
}
