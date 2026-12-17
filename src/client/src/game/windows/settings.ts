import type { Shell } from "../board/board";
import { Button } from "../ui/button";
import { paper, text, type Flow } from "../ui/flow";
import { Select } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, SOFT } from "../ui/theme";
import { WIDE, type App, type Tabs, type WindowScene } from "../ui/window";
import type { HallScene } from "../world/hall";
import { ACTIONS, BODY_KEYS, isUsable, MENU_KEYS, type Action } from "../world/keys";
import { OPTIONS, type OptionKey, type Options } from "../world/options";
import type { World } from "../world/world";

const SPACE = 36;
const COLUMNS = 3;
const KEY = 132;
const ROW = 45;
const UNSAVED = "바꿨지만 저장하지 못했습니다. 새로고침하면 처음으로 돌아갑니다.";

const TABS = [
  { key: "keys", title: "키 입력", icon: "tab_keys" },
  { key: "profile", title: "프로필", icon: "tab_profile" },
  { key: "account", title: "계정", icon: "tab_account" },
  { key: "display", title: "디스플레이", icon: "tab_display" },
];
const CALM: Record<string, string> = {
  keys: "바꿀 칸을 누른 뒤 새 키를 누르세요. 이 브라우저에만 저장됩니다.",
  account: "",
  display: "이 브라우저에만 저장됩니다.",
};

export class Settings implements App {
  private shell!: WindowScene;
  private framed!: Shell;
  private tab = "keys";
  private waiting: Action | null = null;

  constructor(
    private readonly world: World,
    private readonly hall: HallScene,
  ) {}

  open(shell: WindowScene) {
    this.shell = shell;
    this.framed = {
      show: (page, at) => shell.show({ ...page, tabs: this.tabs() }, at),
      say: (words) => shell.say(words),
      place: shell.place,
      get at() {
        return shell.at;
      },
    };
    this.draw();
  }

  shut() {
    this.hush();
    this.world.profile.shut();
  }

  private hush() {
    this.waiting = null;
    this.world.keys.listening = null;
  }

  private tabs(): Tabs {
    const pick = (key: string) => {
      this.hush();
      this.world.profile.shut();
      this.tab = key;
      this.draw();
    };
    return { items: TABS, at: this.tab, pick };
  }

  private draw(at = 0) {
    if (this.tab === "profile") return this.world.profile.open(this.framed);
    const bodies: Record<string, (flow: Flow) => void> = {
      keys: (flow) => this.keys(flow),
      account: (flow) => this.account(flow),
      display: (flow) => this.display(flow),
    };
    this.shell.show({ title: "설정", calm: CALM[this.tab], tabs: this.tabs(), body: bodies[this.tab] }, at);
  }

  private redraw(words: string) {
    this.draw(this.shell.at);
    if (words) this.shell.say(words);
  }

  private keys(flow: Flow) {
    const { scene } = flow;
    const sheet = paper(scene, "card", WIDE, 27, (inner) => {
      inner.text("키 입력", { size: SIZE.body, bold: true });
      const wide = Math.floor((inner.width - SPACE * (COLUMNS - 1)) / COLUMNS);
      const column = (i: number, title: string) => {
        const made = inner.column(i * (wide + SPACE), wide, 12);
        made.text(title, { size: SIZE.small, color: SOFT, bold: true });
        return made;
      };
      const body = column(0, "움직임");
      const menu = column(1, "화면 메뉴");
      const rest = column(2, "바꿀 수 없는 조작");
      for (const action of BODY_KEYS) this.key(body, action);
      body.put(new Button(scene, "처음 키로", () => this.reset()), 24);
      for (const action of MENU_KEYS) this.key(menu, action);
      for (const [name, keys] of [["창 닫기", "Esc"], ["채팅 보내기", "Enter"], ["화면 옮기기", "끌기"], ["확대와 축소", "휠"]]) rest.pair(name, keys, { label: 138, size: SIZE.small, gap: 9 });
      this.choice(rest, "target");
      this.choice(rest, "hover");
      inner.y = Math.max(body.y, menu.y, rest.y);
    });
    flow.put(sheet.box);
  }

  private choice<K extends OptionKey>(flow: Flow, key: K) {
    const { title, choices } = OPTIONS[key];
    flow.text(title, { size: SIZE.small, color: SOFT, bold: true }, 18);
    const pick = (value: string) => this.redraw(this.world.choose(key, value as Options[K]) ? "" : UNSAVED);
    flow.put(new Select(flow.scene, this.shell.place, choices as readonly Option[] as Option[], this.world.options[key], pick, { width: flow.width }), 6);
  }

  private key(flow: Flow, action: Action) {
    const { scene } = flow;
    const top = flow.y + 6;
    const on = this.waiting === action;
    const name = text(scene, ACTIONS[action].title);
    const button = new Button(scene, on ? "누르세요" : this.world.keys.name(action), () => this.listen(action), { width: KEY, height: ROW, on, size: SIZE.small });
    flow.box.add([name.setPosition(flow.x, top + Math.round((ROW - name.height) / 2)), button.setPosition(flow.x + flow.width - KEY, top)]);
    flow.y = top + ROW;
  }

  private listen(action: Action) {
    const { keys } = this.world;
    this.waiting = action;
    keys.listening = ({ code }) => {
      this.hush();
      if (code === "Escape") return this.redraw("");
      if (!isUsable(code)) return this.redraw("그 키는 쓸 수 없습니다. 글자, 숫자, 방향키를 써 주세요.");
      const other = keys.bind(action, code);
      const title = other && ACTIONS[other].title;
      this.keep(other ? `‘${title}’ 키와 맞바꿨습니다. 이제 ‘${title}’ 키는 ${keys.name(other)}입니다.` : "");
    };
    this.redraw("누를 키를 기다립니다. Esc를 누르면 그만둡니다.");
  }

  private reset() {
    this.hush();
    this.world.keys.reset();
    this.keep("처음 키로 돌렸습니다.");
  }

  private keep(words: string) {
    this.world.events.emit("keys");
    this.redraw(this.world.keys.keep() ? words : UNSAVED);
  }

  private account(flow: Flow) {
    const { nickname, login_id, mattermost_username } = this.world.me;
    const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
      inner.text("계정", { size: SIZE.body, bold: true });
      inner.y += 6;
      inner.pair("닉네임", nickname, { label: 162 });
      inner.pair("아이디", login_id, { label: 162 });
      inner.pair("Mattermost", mattermost_username, { label: 162 });
      inner.put(new Button(inner.scene, "로그아웃", () => void this.world.logout(), { look: "red" }), 30);
    });
    flow.put(sheet.box);
  }

  private display(flow: Flow) {
    const { scene } = flow;
    const look = (move: () => void) => () => {
      move();
      this.shell.close();
    };
    const sheet = paper(scene, "card", WIDE, 36, (inner) => {
      inner.text("디스플레이", { size: SIZE.body, bold: true });
      inner.text("화면 보기", { size: SIZE.small, color: SOFT, bold: true }, 27);
      inner.row([new Button(scene, "맵 전체 보기", look(() => this.hall.showAll())), new Button(scene, "내 캐릭터로", look(() => this.hall.showPlayer()))], { gap: 9 });
      this.option(inner, "map");
      this.option(inner, "bodies");
    });
    flow.put(sheet.box);
  }

  private option<K extends OptionKey>(flow: Flow, key: K) {
    const { title, choices } = OPTIONS[key];
    flow.text(title, { size: SIZE.small, color: SOFT, bold: true }, 27);
    const pick = (value: Options[K]) => this.redraw(this.world.choose(key, value) ? "" : UNSAVED);
    flow.row(
      choices.map(([value, label]) => new Button(flow.scene, label, () => pick(value as Options[K]), { on: this.world.options[key] === value })),
      { gap: 9 },
    );
  }
}
