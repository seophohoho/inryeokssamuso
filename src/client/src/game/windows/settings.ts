import { CLICK, Speaker, type SoundName } from "../sounds";
import { Button } from "../ui/button";
import { paper, text, type Flow } from "../ui/flow";
import { Slider } from "../ui/inputs";
import { SIZE, SOFT, WINE } from "../ui/theme";
import { WIDE, type App, type Tabs, type WindowScene } from "../ui/window";
import { ACTIONS, BODY_KEYS, canBind, isPanelKey, MENU_KEYS, PANEL_KEYS, plain, type Action } from "../world/keys";
import { CHOICES, LOUDEST, VOLUME_KEYS, VOLUMES, type ChoiceKey, type Options, type VolumeKey } from "../world/options";
import type { World } from "../world/world";
import { GUIDE_KEYS, GUIDES, openGuide } from "./guide";
import { openRename } from "./rename";

const SPACE = 36;
const COLUMNS = 3;
const KEY = 132;
const ROW = 36;
const ROW_GAP = 3;
const SAMPLES: Record<VolumeKey, SoundName> = { sound: "land_common", effect: CLICK };
const UNSAVED = "바꿨지만 저장하지 못했습니다. 새로고침하면 처음으로 돌아갑니다.";
const BARRED = "F1~F12, Ctrl, Alt, Cmd(Win) 같은 키는 등록할 수 없습니다. 브라우저가 쓰는 키입니다.";
const PANEL_ONLY = "창 닫기와 채팅 보내기에는 Esc, Enter, Tab, Ins, PgUp, PgDn만 등록할 수 있습니다.";
const PANEL_WRONG = "그 키는 창 닫기와 채팅 보내기에 등록할 수 없습니다.";
const WRONG = "그 키는 등록할 수 없습니다.";

const TABS = [
  { key: "keys", title: "키 입력", icon: "tab_keys" },
  { key: "account", title: "계정", icon: "tab_account" },
  { key: "display", title: "디스플레이", icon: "tab_display" },
  { key: "sound", title: "소리", icon: "tab_sound" },
];
const CALM: Record<string, string> = {
  keys: "바꿀 칸을 누른 뒤 새 키를 누르세요. 이 브라우저에만 저장됩니다.",
  account: "",
  display: "이 브라우저에만 저장됩니다.",
  sound: "이 브라우저에만 저장됩니다.",
};

export class Settings implements App {
  private shell!: WindowScene;
  private speaker!: Speaker;
  private tab = "keys";
  private waiting: Action | null = null;
  private isShut = false;

  constructor(private readonly world: World) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.speaker = new Speaker(shell, this.world.options);
    this.draw();
  }

  shut() {
    this.isShut = true;
    this.hush();
  }

  private hush() {
    this.waiting = null;
    this.world.keys.listening = null;
  }

  private tabs(): Tabs {
    const pick = (key: string) => {
      this.hush();
      this.tab = key;
      this.draw();
    };
    return { items: TABS, at: this.tab, pick };
  }

  private draw(at = 0) {
    const bodies: Record<string, (flow: Flow) => void> = {
      keys: (flow) => this.keys(flow),
      account: (flow) => this.account(flow),
      display: (flow) => this.display(flow),
      sound: (flow) => this.sound(flow),
    };
    this.shell.show({ title: "설정", calm: CALM[this.tab], tabs: this.tabs(), body: bodies[this.tab] }, at);
  }

  private redraw(words: string) {
    this.draw(this.shell.at);
    if (words) this.shell.say(words);
  }

  private keys(flow: Flow) {
    const { scene } = flow;
    const sheet = paper(scene, "card", WIDE, 24, (inner) => {
      inner.text("키 입력", { size: SIZE.body, bold: true });
      const wide = Math.floor((inner.width - SPACE * (COLUMNS - 1)) / COLUMNS);
      const column = (i: number, title: string) => {
        const made = inner.column(i * (wide + SPACE), wide, 9);
        made.text(title, { size: SIZE.small, color: SOFT, bold: true });
        return made;
      };
      const body = column(0, "이동");
      const menu = column(1, "화면 메뉴");
      const panel = column(2, "시스템");
      for (const action of BODY_KEYS) this.key(body, action);
      for (const action of MENU_KEYS) this.key(menu, action);
      for (const action of PANEL_KEYS) this.key(panel, action);
      inner.y = Math.max(body.y, menu.y, panel.y);
      inner.text(BARRED, { size: SIZE.small, bold: true, color: WINE }, 12);
      inner.text(PANEL_ONLY, { size: SIZE.small, bold: true, color: WINE }, 6);
      inner.middle(new Button(scene, "키 리셋", () => this.reset(), { height: 45 }), 12);
    });
    flow.put(sheet.box);
  }

  private key(flow: Flow, action: Action) {
    const { scene } = flow;
    const top = flow.y + ROW_GAP;
    const on = this.waiting === action;
    const name = text(scene, ACTIONS[action].title);
    const button = new Button(scene, on ? "누르세요" : this.world.keys.name(action), () => this.listen(action), { width: KEY, height: ROW, on, size: SIZE.small });
    flow.box.add([name.setPosition(flow.x, top + Math.round((ROW - name.height) / 2)), button.setPosition(flow.x + flow.width - KEY, top)]);
    flow.y = top + ROW;
  }

  private listen(action: Action) {
    const { keys } = this.world;
    if (this.waiting === action) {
      this.hush();
      return this.redraw("");
    }
    this.waiting = action;
    keys.listening = (event) => {
      const code = isPanelKey(action) ? plain(event.code) : event.code;
      this.hush();
      if (!canBind(action, code)) return this.redraw(isPanelKey(action) ? PANEL_WRONG : WRONG);
      const other = keys.bind(action, code);
      const title = other && ACTIONS[other].title;
      this.keep(other ? `‘${title}’ 키와 맞바꿨습니다. 이제 ‘${title}’ 키는 ${keys.name(other)}입니다.` : "");
    };
    this.redraw("누를 키를 기다립니다. 칸을 다시 누르면 그만둡니다.");
  }

  private reset() {
    this.hush();
    this.world.keys.reset();
    this.keep("키를 리셋했습니다.");
  }

  private keep(words: string) {
    this.world.events.emit("keys");
    this.redraw(this.world.keys.keep() ? words : UNSAVED);
  }

  private account(flow: Flow) {
    const { nickname_changes_left: left, nickname_change_limit: limit, login_id, mattermost_username } = this.world.me;
    const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
      inner.text("계정", { size: SIZE.body, bold: true });
      inner.y += 6;
      inner.pair("닉네임", this.world.nickname, { label: 162 });
      inner.pair("아이디", login_id, { label: 162 });
      inner.pair("Mattermost", mattermost_username, { label: 162 });
      inner.row(
        [
          new Button(inner.scene, "로그아웃", () => void this.world.logout(), { look: "red" }),
          new Button(inner.scene, `닉네임 변경 ${left}/${limit}`, () => this.rename(), { off: !left }),
        ],
        { gap: 30 },
      );
    });
    flow.put(sheet.box);
  }

  private rename() {
    openRename(this.shell, this.world, (words) => {
      if (this.isShut) this.world.events.emit("say", words);
      else this.redraw(words);
    });
  }

  private display(flow: Flow) {
    const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
      inner.text("디스플레이", { size: SIZE.body, bold: true });
      this.option(inner, "beacons");
      this.option(inner, "bodies");
      inner.text("튜토리얼 다시 보기", { size: SIZE.small, color: SOFT, bold: true }, 27);
      inner.row(
        GUIDE_KEYS.map((key) => new Button(inner.scene, GUIDES[key].title, () => openGuide(inner.scene, this.world, key))),
        { gap: 9 },
      );
    });
    flow.put(sheet.box);
  }

  private sound(flow: Flow) {
    this.speaker.load(...Object.values(SAMPLES));
    const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
      inner.text("소리", { size: SIZE.body, bold: true });
      for (const key of VOLUME_KEYS) this.volume(inner, key);
    });
    flow.put(sheet.box);
  }

  private volume(flow: Flow, key: VolumeKey) {
    const { title, words } = VOLUMES[key];
    const sample = SAMPLES[key];
    flow.text(title, { size: SIZE.small, color: SOFT, bold: true }, 27);
    flow.text(words, { size: SIZE.small, color: SOFT }, 3);
    const pick = (value: number) => {
      if (!this.world.choose(key, value)) this.shell.say(UNSAVED);
      this.speaker.stop(sample);
      this.speaker.play(sample);
    };
    flow.put(new Slider(flow.scene, this.shell.place, LOUDEST, this.world.options[key], pick), 12);
  }

  private option<K extends ChoiceKey>(flow: Flow, key: K) {
    const { title, choices } = CHOICES[key];
    flow.text(title, { size: SIZE.small, color: SOFT, bold: true }, 27);
    const pick = (value: Options[K]) => this.redraw(this.world.choose(key, value) ? "" : UNSAVED);
    flow.row(
      choices.map(([value, label]) => new Button(flow.scene, label, () => pick(value as Options[K]), { on: this.world.options[key] === value })),
      { gap: 9 },
    );
  }
}
