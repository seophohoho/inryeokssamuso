import * as Phaser from "phaser";
import { closetFile, queueAssets } from "./assets";
import { HEIGHT, WIDTH } from "./size";
import { playClicks, queueSounds } from "./sounds";
import { text } from "./ui/flow";
import { BLUE, IVORY, LINEN, RIM } from "./ui/theme";
import type { World } from "./world/world";

const BAR = { w: 480, h: 18 };

export class BootScene extends Phaser.Scene {
  constructor(private readonly world: World) {
    super("boot");
  }

  init() {
    this.textures.on(Phaser.Textures.Events.ADD, (_key: string, texture: Phaser.Textures.Texture) => texture.setFilter(Phaser.Textures.FilterMode.NEAREST));
    playClicks(this, this.world.options);
  }

  preload() {
    const x = (WIDTH - BAR.w) / 2;
    const y = HEIGHT / 2;
    this.add.rectangle(x - 6, y - 6, BAR.w + 12, BAR.h + 12, IVORY).setOrigin(0).setStrokeStyle(3, RIM);
    const bar = this.add.rectangle(x, y, 0, BAR.h, BLUE).setOrigin(0);
    this.load.on(Phaser.Loader.Events.PROGRESS, (done: number) => bar.setSize(BAR.w * done, BAR.h));
    queueAssets(this);
    queueSounds(this, this.world.options);
  }

  async create() {
    if (this.load.totalFailed) {
      const words = text(this, "게임 파일을 불러오지 못했습니다. 새로고침해 주세요.", { color: LINEN });
      this.add.existing(words.setPosition(Math.round((WIDTH - words.width) / 2), HEIGHT / 2 + 48));
      return;
    }
    await this.world.load(closetFile(this)).catch(() => {});
    if (!this.sys.isActive()) return;
    const { needs_onboarding } = this.world.me;
    if (needs_onboarding || this.world.isNaming) {
      this.scene.start("onboarding", { step: needs_onboarding ? "intro" : "avatar" });
      return;
    }
    this.scene.start("hud");
  }
}
