import * as Phaser from "phaser";

export const NPC_LINE_KEY = "npcLine";

const FONT = '"Apple SD Gothic Neo", "Noto Sans KR", -apple-system, sans-serif';

export class OnboardingScene extends Phaser.Scene {
  private bubbleText!: Phaser.GameObjects.Text;
  private typing: Phaser.Time.TimerEvent | null = null;
  private reducedMotion = false;

  constructor() {
    super("onboarding");
  }

  create() {
    this.reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const { width, height } = this.scale;
    this.drawRoom(width, height);
    const npc = this.drawNpc(190, 142);
    this.drawDesk();
    this.drawBubble();

    if (!this.reducedMotion) {
      this.tweens.add({ targets: npc, y: npc.y - 4, duration: 900, yoyo: true, repeat: -1, ease: "Sine.easeInOut" });
    }

    const lineKey = `${Phaser.Data.Events.CHANGE_DATA_KEY}${NPC_LINE_KEY}`;
    const onSet = (_parent: unknown, key: string, value: unknown) => {
      if (key === NPC_LINE_KEY) this.say(String(value));
    };
    const onChange = (_parent: unknown, value: unknown) => this.say(String(value));
    this.registry.events.on(Phaser.Data.Events.SET_DATA, onSet);
    this.registry.events.on(lineKey, onChange);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.registry.events.off(Phaser.Data.Events.SET_DATA, onSet);
      this.registry.events.off(lineKey, onChange);
      this.typing?.remove(false);
    });

    const initial = this.registry.get(NPC_LINE_KEY);
    if (typeof initial === "string") this.say(initial);
  }

  private say(text: string) {
    this.typing?.remove(false);
    this.typing = null;
    if (this.reducedMotion || text.length === 0) {
      this.bubbleText.setText(text);
      return;
    }
    this.bubbleText.setText("");
    let shown = 0;
    this.typing = this.time.addEvent({
      delay: 28,
      repeat: text.length - 1,
      callback: () => {
        shown += 1;
        this.bubbleText.setText(text.slice(0, shown));
      },
    });
  }

  private drawRoom(width: number, height: number) {
    const g = this.add.graphics();
    g.fillStyle(0xeef1f7, 1).fillRect(0, 0, width, height);
    g.fillStyle(0xd8c7ad, 1).fillRect(0, 226, width, height - 226);
    g.fillStyle(0xc9b79b, 1).fillRect(0, 226, width, 4);
    g.fillStyle(0xdbe4f5, 1).fillRoundedRect(60, 28, 150, 96, 6);
    g.lineStyle(4, 0xffffff, 1).strokeRoundedRect(60, 28, 150, 96, 6);
    g.lineStyle(3, 0xffffff, 1).lineBetween(135, 28, 135, 124).lineBetween(60, 76, 210, 76);
  }

  private drawNpc(x: number, y: number) {
    const body = this.add.graphics();
    body.fillStyle(0x2f5bea, 1).fillRoundedRect(-44, 28, 88, 96, 18);
    body.fillStyle(0xffffff, 1).fillTriangle(-14, 28, 14, 28, 0, 52);
    const head = this.add.graphics();
    head.fillStyle(0xf4d3b0, 1).fillCircle(0, 0, 36);
    head.fillStyle(0x3a2a20, 1).slice(0, -2, 38, Phaser.Math.DegToRad(180), Phaser.Math.DegToRad(360), false).fillPath();
    head.fillStyle(0x1c2330, 1).fillCircle(-13, 2, 4).fillCircle(13, 2, 4);
    head.lineStyle(3, 0x1c2330, 1).beginPath().arc(0, 10, 10, Phaser.Math.DegToRad(20), Phaser.Math.DegToRad(160), false).strokePath();
    return this.add.container(x, y, [body, head]);
  }

  private drawDesk() {
    const g = this.add.graphics();
    g.fillStyle(0x8b6b4a, 1).fillRoundedRect(40, 200, 300, 70, 8);
    g.fillStyle(0xa68360, 1).fillRoundedRect(40, 200, 300, 14, 8);
    g.fillStyle(0xffffff, 1).fillRoundedRect(150, 226, 80, 28, 4);
    this.add.text(190, 240, "접수원", { fontFamily: FONT, fontSize: "16px", color: "#1c2330" }).setOrigin(0.5);
  }

  private drawBubble() {
    const g = this.add.graphics();
    g.fillStyle(0xffffff, 1).fillRoundedRect(380, 36, 540, 148, 16);
    g.lineStyle(2, 0xd9dde5, 1).strokeRoundedRect(380, 36, 540, 148, 16);
    g.fillStyle(0xffffff, 1).fillTriangle(381, 96, 360, 110, 381, 124);
    g.lineStyle(2, 0xd9dde5, 1).beginPath().moveTo(381, 96).lineTo(360, 110).lineTo(381, 124).strokePath();
    g.fillStyle(0xffffff, 1).fillRect(379, 97, 3, 26);
    this.bubbleText = this.add.text(408, 58, "", {
      fontFamily: FONT,
      fontSize: "22px",
      color: "#1c2330",
      lineSpacing: 8,
      wordWrap: { width: 484, useAdvancedWrap: true },
    });
  }
}
