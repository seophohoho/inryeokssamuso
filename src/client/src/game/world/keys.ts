const KEY = "guild_hall.keys";

export const ACTIONS = {
  up: { title: "위로", code: "KeyW" },
  down: { title: "아래로", code: "KeyS" },
  left: { title: "왼쪽으로", code: "KeyA" },
  right: { title: "오른쪽으로", code: "KeyD" },
  use: { title: "상호작용", code: "KeyE" },
  chat: { title: "채팅", code: "Enter" },
  run: { title: "뛰기", code: "KeyR" },
  ride: { title: "탈것", code: "KeyV" },
  profile: { title: "프로필", code: "KeyP" },
  settings: { title: "설정", code: "KeyO" },
  shop: { title: "상점", code: "KeyB" },
  wardrobe: { title: "옷장", code: "KeyC" },
  channel: { title: "채널 변경", code: "KeyH" },
  home: { title: "메인 화면", code: "Escape" },
  close: { title: "창 닫기", code: "Escape" },
  send: { title: "채팅 보내기", code: "Enter" },
} as const;

export type Action = keyof typeof ACTIONS;
type Binds = Record<Action, string>;

export const ACTION_KEYS = Object.keys(ACTIONS) as Action[];
export const BODY_KEYS = ["up", "down", "left", "right", "use"] as const satisfies Action[];
export const MENU_KEYS = ["channel", "chat", "run", "ride", "profile", "settings", "shop", "wardrobe", "home"] as const satisfies Action[];
export const PANEL_KEYS = ["close", "send"] as const satisfies Action[];
export type MenuKey = (typeof MENU_KEYS)[number];
export type PanelKey = (typeof PANEL_KEYS)[number];

const PLAY_KEYS: Action[] = [...BODY_KEYS, ...MENU_KEYS];
const GROUPS: Action[][] = [PLAY_KEYS, [...PANEL_KEYS]];
const groupOf = (action: Action) => GROUPS.find((group) => group.includes(action))!;

export const isMenuKey = (action: Action): action is MenuKey => MENU_KEYS.some((key) => key === action);

const NAMES: Record<string, string> = {
  Escape: "Esc",
  ShiftLeft: "LShift",
  ShiftRight: "RShift",
  ArrowUp: "↑",
  ArrowDown: "↓",
  ArrowLeft: "←",
  ArrowRight: "→",
  Minus: "-",
  Equal: "=",
  BracketLeft: "[",
  BracketRight: "]",
  Backslash: "\\",
  Semicolon: ";",
  Quote: "'",
  Comma: ",",
  Period: ".",
  Slash: "/",
  Backquote: "`",
  Backspace: "Bksp",
  Insert: "Ins",
  Delete: "Del",
  PageUp: "PgUp",
  PageDown: "PgDn",
  NumpadAdd: "Num +",
  NumpadSubtract: "Num -",
  NumpadMultiply: "Num *",
  NumpadDivide: "Num /",
  NumpadDecimal: "Num .",
  NumpadEnter: "Num Ent",
};
const PLAY = /^(Key[A-Z]|Digit\d|Numpad\w+|Arrow\w+|Space|Enter|Escape|Tab|Shift(Left|Right)|Backspace|Insert|Delete|Home|End|PageUp|PageDown|Minus|Equal|Bracket(Left|Right)|Backslash|Semicolon|Quote|Comma|Period|Slash|Backquote)$/;
const PANEL = /^(Escape|Enter|Tab|Insert|PageUp|PageDown)$/;

export const isPanelKey = (action: Action): action is PanelKey => PANEL_KEYS.some((key) => key === action);
export const plain = (code: string) => (code === "NumpadEnter" ? "Enter" : code);
export const canBind = (action: Action, code: string) => (isPanelKey(action) ? PANEL : PLAY).test(code);
export const keyName = (code: string) => NAMES[code] ?? code.replace(/^(Key|Digit)/, "").replace(/^Numpad/, "Num ");

const fresh = () => Object.fromEntries(ACTION_KEYS.map((action) => [action, ACTIONS[action].code])) as Binds;

function recall(): Binds {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    const binds = fresh();
    for (const group of GROUPS) {
      const known = group.filter((action) => saved[action] !== undefined);
      const codes = new Set<unknown>(known.map((action) => saved[action]));
      const sound = known.every((action) => typeof saved[action] === "string" && canBind(action, saved[action])) && codes.size === known.length;
      if (!sound) return fresh();
      for (const action of known) binds[action] = saved[action];
      for (const action of group.filter((each) => !known.includes(each))) {
        if (codes.has(binds[action])) binds[action] = group.map((each) => ACTIONS[each].code).find((code) => !codes.has(code))!;
        codes.add(binds[action]);
      }
    }
    return binds;
  } catch {
    return fresh();
  }
}

export class Keys {
  listening: ((event: KeyboardEvent) => void) | null = null;
  private binds = recall();

  name(action: Action) {
    return keyName(this.binds[action]);
  }

  actionOf(code: string) {
    return PLAY_KEYS.find((action) => this.binds[action] === code) ?? null;
  }

  is(action: PanelKey, code: string) {
    return this.binds[action] === plain(code);
  }

  bind(action: Action, code: string) {
    const loser = groupOf(action).find((each) => this.binds[each] === code) ?? null;
    if (loser === action) return null;
    if (loser) this.binds[loser] = this.binds[action];
    this.binds[action] = code;
    return loser;
  }

  reset() {
    this.binds = fresh();
  }

  keep() {
    try {
      localStorage.setItem(KEY, JSON.stringify(this.binds));
      return true;
    } catch {
      return false;
    }
  }
}
