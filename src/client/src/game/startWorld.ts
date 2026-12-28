import * as Phaser from "phaser";
import type { Me } from "@shared/types/contracts";
import type { TimeOfDay } from "@/shared/timeOfDay";
import { watchActivity } from "./activity";
import { BootScene } from "./boot";
import { CurtainScene } from "./hud/curtain";
import { HudScene } from "./hud/hud";
import type { Link, LinkState } from "./net/link";
import { OnboardingScene } from "./onboarding/scene";
import { ScoutScene } from "./scout/show";
import { HEIGHT, WIDTH } from "./size";
import { click } from "./sounds";
import { PopupScene } from "./ui/popup";
import { WindowScene } from "./ui/window";
import { HallScene } from "./world/hall";
import { World } from "./world/world";

interface GameHooks {
  logout: () => void;
  leaveReplaced: () => void;
  refreshMe: () => void;
  setMenu: (link?: Link) => void;
}

export function startWorld(parent: HTMLElement, me: Me, { logout, leaveReplaced, refreshMe, setMenu }: GameHooks, time: TimeOfDay | null) {
  const world = new World(me, logout, time);
  world.events.on("renamed", refreshMe);
  world.link.events.on("state", (state: LinkState) => state === "replaced" && leaveReplaced());
  const unwatch = watchActivity(() => world.link.studying);
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent,
    width: WIDTH,
    height: HEIGHT,
    backgroundColor: "#2e2e30",
    banner: false,
    input: { activePointers: 2 },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene: [
      new BootScene(world),
      new OnboardingScene(world, refreshMe),
      new HallScene(world),
      new HudScene(world, setMenu),
      new WindowScene(),
      new CurtainScene(),
      new PopupScene(),
      new ScoutScene(world.options),
    ],
  });
  game.sound.pauseOnBlur = false;
  game.events.on(Phaser.Core.Events.HIDDEN, () => game.sound.pauseAll());
  game.events.on(Phaser.Core.Events.VISIBLE, () => game.sound.resumeAll());
  let resumeChannel = 0;
  const hide = () => {
    resumeChannel = ["joined", "joining", "reconnecting"].includes(world.link.state) ? world.link.channel : 0;
    world.link.leave();
  };
  const show = ({ persisted }: PageTransitionEvent) => {
    if (persisted && resumeChannel) void world.link.enter(resumeChannel);
  };
  window.addEventListener("pagehide", hide);
  window.addEventListener("pageshow", show);
  const stop = () => {
    unwatch();
    window.removeEventListener("pagehide", hide);
    window.removeEventListener("pageshow", show);
    world.link.events.removeAllListeners();
    world.link.leave();
    game.destroy(true);
  };
  return { stop, click: () => click({ game }) };
}
