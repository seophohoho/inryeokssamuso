import * as Phaser from "phaser";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { closeField, openedField } from "../ui/field";
import { paper, text } from "../ui/flow";
import { hintOver } from "../ui/hint";
import { Keycap } from "../ui/keycap";
import type { PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import { ceil3, SIZE, SOFT } from "../ui/theme";
import type { App, WindowScene } from "../ui/window";
import type { HallScene } from "../world/hall";
import { ACTIONS, isMenuKey, MENU_KEYS, type MenuKey } from "../world/keys";
import type { Spot } from "../world/room";
import type { World } from "../world/world";
import { Settings } from "../windows/settings";
import { Shop } from "../windows/shop";
import { Wardrobe } from "../windows/wardrobe";
import { openChannels } from "./channels";
import { Chat } from "./chat";
import { Overhead } from "./overhead";
import { Status } from "./status";

const EDGE = 24;
const BUTTON = 60;
const ICON = 2;
const SPACE = 12;
const CAP = 18;
const TALK = { x: 618, w: 762 };

const TOAST = 4000;

export class HudScene extends Phaser.Scene {
  private frame!: Phaser.GameObjects.Container;
  private bubble!: Phaser.GameObjects.Container;
  private talking: Phaser.GameObjects.Container | null = null;
  private said: string | null = null;
  private overhead!: Overhead;
  private status!: Status;
  private readonly buttons = new Map<MenuKey, Button>();
  private readonly heard = new WeakSet<KeyboardEvent>();
  private caps!: Phaser.GameObjects.Container;
  private toast: Phaser.GameObjects.Container | null = null;
  private chat!: Chat;
  private window!: WindowScene;
  private popup!: PopupScene;
  private hall!: HallScene;

  constructor(private readonly world: World) {
    super("hud");
  }

  get isBusy() {
    return this.window.isOpen || this.talking !== null || this.chat.isOpen || openedField() !== null;
  }

  create() {
    this.window = this.scene.get("window") as WindowScene;
    this.popup = this.scene.get("popup") as PopupScene;
    this.hall = this.scene.get("hall") as HallScene;
    this.frame = this.add.container();
    const { me, channel, study, events } = this.world;
    this.overhead = new Overhead(this, this.frame, me.mattermost_username, () => study.since);
    this.bubble = new Phaser.GameObjects.Container(this).setVisible(false);
    this.frame.add(this.bubble);
    this.status = new Status(this, this.frame);
    this.menu();
    this.chat = new Chat(
      this,
      this.frame,
      me.nickname,
      (words) => this.overhead.say(words),
      () => this.hall.rest(),
    );
    this.chat.enter(channel);
    const say = (words: string) => this.say(words);
    const mark = () => {
      this.mark();
      this.chat.invite(this.world.keys.name("chat"));
    };
    mark();
    events.on("say", say).on("keys", mark);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => events.off("say", say).off("keys", mark));
    this.input.keyboard!.on("keydown", (event: KeyboardEvent) => this.press(event));
    this.input.keyboard!.on("keyup", (event: KeyboardEvent) => this.hall.lift(event.code));
  }

  follow(spot: Spot) {
    this.overhead.follow(spot);
    this.status.show(this.hall.roomName, this.world.points);
    this.buttons.get("run")!.setOn(this.world.running);
    this.buttons.get("study")!.setOn(this.world.study.since !== null);
    this.buttons.get("chat")!.setOn(this.chat.isOpen);
  }

  covers(pointer: Phaser.Input.Pointer) {
    return this.input.hitTestPointer(pointer).length > 0;
  }

  use(facility: string | null, title: string) {
    if (facility === "wardrobe") this.show(new Wardrobe(this.world));
    else if (facility && this.world.boards[facility]) this.show(this.world.boards[facility]);
    else this.talk(title, "아직 연결한 기능이 없습니다.");
  }

  prompt(title: string | null, at?: Spot) {
    this.bubble.setVisible(title !== null);
    if (title === null || !at) return;
    const letter = this.world.keys.name("use");
    if (title + letter !== this.said) {
      this.said = title + letter;
      this.bubble.removeAll(true);
      const key = new Keycap(this, letter).setPosition(9, 8);
      const name = text(this, title, { size: SIZE.small }).setPosition(key.width + 21, 10);
      const wide = ceil3(name.x + name.width + 15);
      const back = new Skin(this, "tip", wide, 48);
      this.bubble.add([back, key, name]).setSize(wide, 48);
    }
    const x = Phaser.Math.Clamp(Math.round(at.x - this.bubble.width / 2), 12, WIDTH - this.bubble.width - 12);
    const y = Phaser.Math.Clamp(Math.round(at.y - 48 - 9), 12, HEIGHT - 60);
    this.bubble.setPosition(x, y);
  }

  private show(app: App) {
    closeField();
    this.hall.rest();
    this.hush();
    this.window.start(this, app);
  }

  private talk(title: string, words: string) {
    closeField();
    this.hall.rest();
    this.hush();
    const cover = new Phaser.GameObjects.Zone(this, 0, 0, WIDTH, HEIGHT).setOrigin(0).setInteractive();
    cover.on("pointerup", () => this.hush());
    const { box } = paper(this, "panel", TALK.w, 36, (flow) => {
      flow.text(title, { size: SIZE.body, bold: true });
      flow.text(words, {}, 6);
      flow.text("누르면 닫힙니다.", { size: SIZE.small, color: SOFT }, 12);
    });
    box.setPosition(TALK.x, HEIGHT - EDGE - box.height);
    this.talking = new Phaser.GameObjects.Container(this, 0, 0, [cover, box]);
    this.frame.add(this.talking);
  }

  private hush() {
    this.talking?.destroy();
    this.talking = null;
  }

  private say(words: string) {
    this.toast?.destroy();
    const label = text(this, words, { bold: true });
    const wide = ceil3(label.width + 54);
    const toast = new Phaser.GameObjects.Container(this, Math.round((WIDTH - wide) / 2), 36, [new Skin(this, "tip", wide, 60), label.setPosition(27, Math.round((60 - label.height) / 2))]);
    this.toast = toast;
    this.frame.add(toast);
    const gone = () => {
      toast.destroy();
      if (this.toast === toast) this.toast = null;
    };
    this.tweens.add({ targets: toast, alpha: 0, delay: TOAST, duration: 250, onComplete: gone });
  }

  private change(channel: number) {
    this.world.channel = channel;
    this.chat.enter(channel);
    this.say(`${channel}채널로 옮겼습니다.`);
  }

  private menu() {
    const left = WIDTH - EDGE - MENU_KEYS.length * (BUTTON + SPACE) + SPACE;
    let chatting = false;
    MENU_KEYS.forEach((action, i) => {
      const done = () => {
        if (action !== "chat" || !chatting) this.run(action);
      };
      const button = new Button(this, "", done, { icon: `menu_${action}`, scale: ICON, width: BUTTON, height: BUTTON });
      if (action === "chat") button.skin.on("pointerdown", () => (chatting = this.chat.isOpen));
      this.buttons.set(action, button);
      this.frame.add(button.setPosition(left + i * (BUTTON + SPACE), HEIGHT - EDGE - BUTTON));
      hintOver(button.skin, this.frame, ACTIONS[action].title, CAP + SPACE);
    });
    this.caps = new Phaser.GameObjects.Container(this);
    this.frame.add(this.caps);
  }

  private mark() {
    this.caps.removeAll(true);
    for (const [action, { x, y }] of this.buttons) {
      const cap = new Keycap(this, this.world.keys.name(action), { tall: 27, pad: 6, most: BUTTON + SPACE - 3 });
      this.caps.add(cap.setPosition(x + Math.round((BUTTON - cap.width) / 2), y - CAP));
    }
  }

  private run(action: MenuKey) {
    const { world } = this;
    if (action === "chat") this.chat.open();
    else if (action === "run") world.running = !world.running;
    else if (action === "study") world.study.toggle();
    else if (action === "settings") this.show(new Settings(world, this.hall));
    else if (action === "shop") this.show(new Shop(world));
    else if (action === "wardrobe") this.show(new Wardrobe(world));
    else {
      this.hall.rest();
      openChannels(this, { right: WIDTH - EDGE, bottom: HEIGHT - EDGE - BUTTON - CAP - SPACE }, world.channel, (channel) => this.change(channel));
    }
  }

  private press(event: KeyboardEvent) {
    if (this.heard.has(event)) return;
    this.heard.add(event);
    if (event.isComposing || event.keyCode === 229) return;
    const { keys } = this.world;
    if (keys.listening) {
      event.preventDefault();
      return keys.listening(event);
    }
    const field = openedField();
    if (field) return field.press(event);
    if (this.chat.isOpen) return event.code === "Escape" ? this.chat.close() : undefined;
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (this.popup.isOpen || this.window.isOpen) {
      if (event.code !== "Escape") return;
      if (this.popup.isOpen) this.popup.close();
      else this.window.close();
      return;
    }
    const action = keys.actionOf(event.code);
    if (action) event.preventDefault();
    if (this.talking) {
      if (!event.repeat && (action === "use" || event.code === "Enter" || event.code === "Escape")) this.hush();
    } else if (action && isMenuKey(action)) {
      if (!event.repeat) this.run(action);
    } else if (action) {
      this.hall.press(action, event);
    }
  }
}
