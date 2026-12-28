import * as Phaser from "phaser";
import type { ChatFailed, ChatMessage, GachaTicketGrant, SeatFailed } from "@shared/types/contracts";
import { timeOfDay } from "@/shared/timeOfDay";
import { closetFile } from "../assets";
import { openSite } from "../board/parts";
import { PATCH_NOTES, REPOSITORY, REPOSITORY_INVITE, WEATHER_SOURCE } from "../links";
import type { Link, LinkState } from "../net/link";
import { hasNews, seeNews } from "../notes";
import { HEIGHT, WIDTH } from "../size";
import { EFFECTS, click, Speaker } from "../sounds";
import { Button } from "../ui/button";
import { closeField, openedField, steerField } from "../ui/field";
import { icon, paper, text } from "../ui/flow";
import { hintOver } from "../ui/hint";
import { Keycap } from "../ui/keycap";
import { openPopup, type PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import { ceil3, SHADE, SIZE, SOFT } from "../ui/theme";
import type { App, WindowScene } from "../ui/window";
import type { HallScene } from "../world/hall";
import { ACTIONS, isMenuKey, MENU_KEYS, type MenuKey } from "../world/keys";
import type { Spot } from "@shared/logic/room";
import { levelOf, type OptionKey } from "../world/options";
import type { World } from "../world/world";
import { Cafe } from "../windows/cafe";
import { openCard, type Met } from "../windows/card";
import { Gacha } from "../windows/gacha";
import { guideIn, openGuide } from "../windows/guide";
import { Reception } from "../windows/reception";
import { Settings } from "../windows/settings";
import { Shop } from "../windows/shop";
import { Wardrobe } from "../windows/wardrobe";
import { Beacons, type Beacon } from "./beacons";
import { Buffs } from "./buff";
import { centered, openChannels } from "./channels";
import { Chat, CHAT_AREA } from "./chat";
import type { CurtainScene } from "./curtain";
import type { ScoutScene } from "../scout/show";
import { NameTag } from "./nametag";
import { Overhead } from "./overhead";
import { Signs, type Sign } from "./signs";
import { Status, STATUS_AREA } from "./status";

const EDGE = 24;
const BUTTON = 60;
const ICON = 2;
const SPACE = 12;
const CAP = 18;
const MENU_LEFT = WIDTH - EDGE - MENU_KEYS.length * (BUTTON + SPACE) + SPACE;
const MENU_AREA = { x: MENU_LEFT, y: HEIGHT - EDGE - BUTTON - CAP, wide: WIDTH - EDGE - MENU_LEFT, tall: BUTTON + CAP };
const SITES = [
  { icon: "menu_github", title: "GitHub", more: REPOSITORY_INVITE, url: REPOSITORY },
  { icon: "menu_notes", title: "패치노트", more: "버전마다 바뀐 내용을 볼 수 있습니다", url: PATCH_NOTES },
];
const SITES_WIDE = SITES.length * (BUTTON + SPACE) - SPACE;
const SITES_AREA = { x: WIDTH - EDGE - SITES_WIDE, y: MENU_AREA.y - SPACE - BUTTON, wide: SITES_WIDE, tall: BUTTON };
const BADGE = 3;
const TALK_LEFT = 618;
const TALK = { x: TALK_LEFT, w: MENU_LEFT - EDGE - TALK_LEFT };

const TOAST = 4000;
const CHAT_FAILS: Record<string, string> = {
  INVALID_CONTENT: "보낼 수 없는 내용입니다.",
  TOO_FAST: "너무 빨리 보냈습니다. 잠시 뒤 다시 보내 주세요.",
  SAVE_FAILED: "메시지를 보내지 못했습니다.",
};
const SEAT_FAILS: Record<string, string> = {
  INVALID_SEAT: "앉을 수 없는 자리입니다.",
  SEAT_TAKEN: "다른 사람이 앉은 자리입니다.",
  TOO_FAR: "자리에 더 가까이 가야 앉을 수 있습니다.",
  STUDY_FAILED: "공부 모드를 시작하지 못했습니다.",
};

export class HudScene extends Phaser.Scene {
  private frame!: Phaser.GameObjects.Container;
  private signs!: Signs;
  private beacons!: Beacons;
  private talking: Phaser.GameObjects.Container | null = null;
  private overhead!: Overhead;
  private others!: Phaser.GameObjects.Container;
  private status!: Status;
  private buffs!: Buffs;
  private readonly buttons = new Map<MenuKey, Button>();
  private readonly heard = new WeakSet<KeyboardEvent>();
  private caps!: Phaser.GameObjects.Container;
  private news!: Phaser.GameObjects.Image;
  private toast: Phaser.GameObjects.Container | null = null;
  private chat!: Chat;
  private window!: WindowScene;
  private popup!: PopupScene;
  private curtain!: CurtainScene;
  private scout!: ScoutScene;
  private hall!: HallScene;
  private sent = 0;
  private inMenu = true;

  constructor(
    private readonly world: World,
    private readonly setMenu: (link?: Link) => void,
  ) {
    super("hud");
  }

  get isBusy() {
    return this.inMenu || this.world.link.state !== "joined" || this.window.isOpen || this.popup.isOpen || this.talking !== null || this.chat.isOpen || openedField() !== null;
  }

  create() {
    this.window = this.scene.get("window") as WindowScene;
    this.popup = this.scene.get("popup") as PopupScene;
    this.hall = this.scene.get("hall") as HallScene;
    this.curtain = this.scene.get("curtain") as CurtainScene;
    this.scout = this.scene.get("scout") as ScoutScene;
    this.frame = this.add.container().setVisible(false);
    const { me, link, events } = this.world;
    this.signs = new Signs(this, this.frame);
    this.beacons = new Beacons(this, this.frame);
    this.others = new Phaser.GameObjects.Container(this);
    this.frame.add(this.others);
    this.overhead = new Overhead(this, this.frame, this.world.nickname, () => this.hall.since, true);
    this.status = new Status(this, this.frame, () => {
      this.hall.rest();
      openSite(WEATHER_SOURCE);
    });
    this.buffs = new Buffs(this, this.frame);
    this.menu();
    this.sites();
    this.chat = new Chat(
      this,
      this.frame,
      me.user_id,
      (words) => {
        const id = String(++this.sent);
        link.send("chat_send", { client_message_id: id, content: words });
        return id;
      },
      () => this.hall.rest(),
      () => this.say("지난 채팅을 불러오지 못했습니다."),
    );
    const say = (words: string) => this.say(words);
    const mark = () => {
      this.mark();
      this.chat.invite(this.world.keys.name("chat"));
    };
    mark();
    const rename = () => this.overhead.rename(this.world.nickname);
    const tune = (key: OptionKey) => {
      if ((key === "effect" || key === "master") && levelOf(this.world.options, "effect")) new Speaker(this, this.world.options).load(...EFFECTS);
    };
    events.on("say", say).on("keys", mark).on("renamed", rename).on("option", tune);
    const heard = {
      state: (state: LinkState) => this.block(state),
      entered: () => this.arrive(),
      gifted: (grants: GachaTicketGrant[]) => this.hall.events.once(Phaser.Scenes.Events.CREATE, () => this.thank(grants)),
      resumed: () => {
        this.curtain.hide();
        this.chat.enter(link.channel);
      },
      chat_message: (message: ChatMessage) => this.hear(message),
      chat_failed: ({ client_message_id, code }: ChatFailed) => {
        this.say(CHAT_FAILS[code] ?? CHAT_FAILS.SAVE_FAILED);
        this.chat.giveBack(client_message_id);
      },
      seat_failed: ({ code }: SeatFailed) => this.say(SEAT_FAILS[code] ?? SEAT_FAILS.STUDY_FAILED),
      travel_failed: () => this.say("이동하지 못했습니다."),
    };
    for (const [name, handler] of Object.entries(heard)) link.events.on(name, handler);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      events.off("say", say).off("keys", mark).off("renamed", rename).off("option", tune);
      for (const [name, handler] of Object.entries(heard)) link.events.off(name, handler);
    });
    this.setMenu(link);
    this.input.keyboard!.on("keydown", (event: KeyboardEvent) => this.press(event));
    this.input.keyboard!.on("keyup", (event: KeyboardEvent) => this.hall.lift(event.code));
  }

  follow(spot: Spot) {
    this.overhead.follow(spot);
    this.status.show(this.hall.roomName, this.world.points, this.world.time ?? timeOfDay(), this.world.link.weather);
    this.buffs.show(this.world.drinking);
    this.buttons.get("run")!.setOn(this.world.running);
    this.buttons.get("ride")!.setOn(this.world.look.riding).setOff(this.world.link.wishedSeat !== null);
    this.buttons.get("chat")!.setOn(this.chat.isOpen);
    this.news.setVisible(hasNews());
    this.guide();
  }

  covers(pointer: Phaser.Input.Pointer) {
    return this.input.hitTestPointer(pointer).length > 0;
  }

  use(facility: string | null, title: string) {
    if (facility === "wardrobe") this.show(new Wardrobe(this.world));
    else if (facility === "reception") this.show(new Reception());
    else if (facility === "gacha") this.show(new Gacha(this.world));
    else if (facility === "cafe") this.show(new Cafe(this.world));
    else if (facility && this.world.boards[facility]) this.show(this.world.boards[facility]);
    else this.talk(title, "아직 연결한 기능이 없습니다.");
  }

  meet(met: Met) {
    this.hall.rest();
    this.hush();
    openCard(this, this.world, met, (student) => this.show(this.world.profileOf(student)));
  }

  stranger(name: string, since: () => number | null) {
    return new Overhead(this, this.others, name, since);
  }

  nameTag() {
    return new NameTag(this, this.others);
  }

  label(signs: Sign[], beacons: Beacon[], dragging = false) {
    const placed = this.signs.show(signs, this.world.keys.name("use"), [SITES_AREA]);
    this.beacons.show(beacons, [STATUS_AREA, ...this.buffs.areas, CHAT_AREA, MENU_AREA, SITES_AREA, ...placed], dragging);
  }

  private show(app: App) {
    closeField();
    this.hall.rest();
    this.hush();
    this.window.start(this, app);
  }

  private guide() {
    const { guides } = this.world;
    if (!guides.size || this.isBusy) return;
    const key = guideIn(this.hall.roomKey, guides);
    if (!key) return;
    this.hall.rest();
    openGuide(this, this.world, key);
  }

  private talk(title: string, words: string) {
    closeField();
    this.hall.rest();
    this.hush();
    const cover = new Phaser.GameObjects.Zone(this, 0, 0, WIDTH, HEIGHT).setOrigin(0).setInteractive();
    cover.on("pointerup", () => this.wave());
    const { box } = paper(this, "panel", TALK.w, 36, (flow) => {
      flow.text(title, { size: SIZE.body, bold: true });
      flow.text(words, {}, 6);
      flow.text("누르면 닫힙니다.", { size: SIZE.small, color: SOFT }, 12);
    });
    box.setPosition(TALK.x, HEIGHT - EDGE - box.height);
    this.talking = new Phaser.GameObjects.Container(this, 0, 0, [cover, box]);
    this.frame.add(this.talking);
  }

  private thank(grants: GachaTicketGrant[]) {
    const events = grants.filter(({ kind }) => kind === "EVENT");
    const total = events.reduce((sum, { ticket_count }) => sum + ticket_count, 0);
    for (const { kind, name, ticket_count } of grants) if (kind === "DAILY") this.say(`${name} ${ticket_count}장을 받았습니다.`);
    if (total) this.talk(events.map(({ name }) => name).join(", "), `뽑기 티켓 ${total}장을 받았습니다. 뽑기기계에서 쓸 수 있습니다.`);
  }

  private wave() {
    click(this);
    this.hush();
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

  private confirmReturn() {
    if (this.isBusy) return;
    this.hall.rest();
    openPopup(this, (popup) => {
      const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0);
      const { box, skin } = paper(popup, "panel", 540, 42, (flow) => {
        flow.text("메인 화면으로 이동하시겠습니까?", { align: "center", bold: true });
        if (this.world.link.studying) flow.text("이동하면 공부 모드가 종료됩니다.", { align: "center", size: SIZE.small, color: SOFT }, 12);
        const no = new Button(popup, "아니요", () => popup.close(), { width: 192, height: BUTTON });
        const yes = new Button(popup, "예", () => {
          popup.close();
          void this.returnToMenu();
        }, { look: "main", width: 192, height: BUTTON });
        flow.row([yes, no], { align: "center", gap: 30, space: 24 });
      });
      skin.setInteractive({ cursor: "default" });
      popup.frame.add([shade, box.setPosition((WIDTH - box.width) / 2, Math.round((HEIGHT - box.height) / 2))]);
    });
  }

  private async returnToMenu() {
    if (this.inMenu || this.world.link.state !== "joined") return;
    this.inMenu = true;
    this.hall.rest();
    this.chat.close();
    this.frame.setVisible(false);
    this.scene.stop("hall");
    const studying = this.world.link.studying;
    if (studying) this.curtain.show(this, { words: "공부 기록을 저장하는 중..." });
    await this.world.leaveChannel();
    if (!this.sys.isActive()) return;
    if (studying) this.curtain.hide();
    this.setMenu(this.world.link);
  }

  private async change(channel: number) {
    const { link } = this.world;
    const studying = link.studying;
    await this.world.moveTo(channel);
    if (!studying && link.state === "joined" && link.channel === channel) this.say(`${channel}채널로 옮겼습니다.`);
  }

  private pick(note?: string) {
    const { link } = this.world;
    openChannels(this, { at: centered(), title: "채널 고르기", now: 0, note, sticky: true, done: (channel) => void link.enter(channel) });
  }

  private block(state: LinkState) {
    if (this.inMenu || state === "joined" || state === "idle") return;
    const { link } = this.world;
    this.hush();
    this.scout.close();
    this.window.close();
    this.popup.close(true);
    closeField();
    this.chat.close();
    this.hall.rest();
    if (state === "joining") this.curtain.show(this, { words: "들어가는 중..." });
    else if (state === "reconnecting") this.curtain.show(this, { words: "재연결중..." });
    else if (state === "replaced") this.curtain.show(this, { words: "다른 곳에서 접속해 로그아웃합니다." });
    else if (state === "lost") this.curtain.show(this, { words: "서버와 연결이 끊겼습니다.", button: { label: "다시 들어가기", done: () => this.pick() } });
    else {
      this.curtain.show(this, {});
      this.pick(state === "full" ? "가득 찬 채널입니다." : link.failure);
    }
  }

  private arrive() {
    const { place, channel } = this.world.link;
    if (!place) return;
    const firstEntry = this.inMenu;
    this.inMenu = false;
    const { mapKey, player } = place;
    this.chat.enter(channel);
    this.hall.events.once(Phaser.Scenes.Events.CREATE, () => {
      if (firstEntry) {
        this.frame.setVisible(true);
        this.setMenu();
      } else if (this.world.link.state === "joined") {
        this.curtain.hide();
      }
    });
    this.scene.launch("hall", { trip: { room: mapKey, x: player.x, y: player.y, facing: player.direction }, zoom: this.hall.magnification });
  }

  private hear(message: ChatMessage) {
    this.chat.hear(message);
    if (message.sender.user_id === this.world.me.user_id) this.overhead.say(message.content);
    else this.hall.say(message.sender.user_id, message.content);
  }

  private menu() {
    let chatting = false;
    MENU_KEYS.forEach((action, i) => {
      const done = () => {
        if (action !== "chat" || !chatting) this.run(action);
      };
      const button = new Button(this, "", done, { icon: `menu_${action}`, scale: ICON, width: BUTTON, height: BUTTON });
      if (action === "chat") button.skin.on("pointerdown", () => (chatting = this.chat.isOpen));
      this.buttons.set(action, button);
      this.frame.add(button.setPosition(MENU_LEFT + i * (BUTTON + SPACE), HEIGHT - EDGE - BUTTON));
      hintOver(button.skin, this.frame, action === "home" ? "메인 화면으로 돌아가기" : ACTIONS[action].title, { gap: CAP + SPACE });
    });
    this.caps = new Phaser.GameObjects.Container(this);
    this.frame.add(this.caps);
  }

  private sites() {
    SITES.forEach(({ icon: name, title, more, url }, i) => {
      const done = () => {
        this.hall.rest();
        if (url === PATCH_NOTES) seeNews();
        openSite(url);
      };
      const button = new Button(this, "", done, { icon: name, scale: ICON, width: BUTTON, height: BUTTON });
      this.frame.add(button.setPosition(SITES_AREA.x + i * (BUTTON + SPACE), SITES_AREA.y));
      hintOver(button.skin, this.frame, title, { more });
    });
    this.news = icon(this, "badge_new", ICON);
    this.frame.add(this.news.setPosition(SITES_AREA.x + SITES_AREA.wide - this.news.displayWidth + BADGE, SITES_AREA.y - BADGE));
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
    else if (action === "ride") world.toggleRide(closetFile(this));
    else if (action === "profile") this.show(world.profile);
    else if (action === "settings") this.show(new Settings(world));
    else if (action === "shop") this.show(new Shop(world));
    else if (action === "home") this.confirmReturn();
    else if (action === "wardrobe") this.show(new Wardrobe(world));
    else {
      this.hall.rest();
      openChannels(this, {
        at: { right: WIDTH - EDGE, bottom: HEIGHT - EDGE - BUTTON - CAP - SPACE },
        title: "채널 변경",
        now: world.link.channel,
        done: (channel) => void this.change(channel),
      });
    }
  }

  private press(event: KeyboardEvent) {
    if (this.heard.has(event)) return;
    this.heard.add(event);
    if (event.isComposing || event.keyCode === 229) return;
    if (this.inMenu || this.world.link.state !== "joined" || !this.hall.scene.isActive()) return;
    const { keys } = this.world;
    if (keys.listening) {
      event.preventDefault();
      return keys.listening(event);
    }
    const closing = keys.is("close", event.code);
    const sending = keys.is("send", event.code);
    if (steerField(event, closing, sending)) return;
    if (this.chat.isOpen) {
      if (!closing) return;
      event.preventDefault();
      return this.chat.close();
    }
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (this.popup.isOpen || this.window.isOpen) {
      if (!closing) return;
      event.preventDefault();
      if (event.repeat) return;
      if (this.popup.isOpen) this.popup.dismiss();
      else if (this.scout.isOpen) this.scout.close();
      else this.window.dismiss();
      return;
    }
    const action = keys.actionOf(event.code);
    if (action || (this.talking && (sending || closing))) event.preventDefault();
    if (this.talking) {
      if (!event.repeat && (action === "use" || sending || closing)) this.wave();
    } else if (action && isMenuKey(action)) {
      if (event.repeat || this.buttons.get(action)?.isOff) return;
      click(this);
      this.run(action);
    } else if (action) {
      this.hall.press(action, event);
    }
  }
}
