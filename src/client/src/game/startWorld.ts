import * as Phaser from "phaser";
import type { Me } from "@shared/types/contracts";
import { BootScene } from "./boot";
import { CurtainScene } from "./hud/curtain";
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
    scene: [new BootScene(world), new OnboardingScene(world, onboarded), new HallScene(world), new HudScene(world), new WindowScene(), new CurtainScene(), new PopupScene()],
  });
  const hide = () => world.link.leave();
  const show = ({ persisted }: PageTransitionEvent) => {
    if (persisted && world.link.channel) void world.link.enter(world.link.channel);
  };
  window.addEventListener("pagehide", hide);
  window.addEventListener("pageshow", show);
  return () => {
    window.removeEventListener("pagehide", hide);
    window.removeEventListener("pageshow", show);
    world.link.events.removeAllListeners();
    world.link.leave();
    game.destroy(true);
  };
}
