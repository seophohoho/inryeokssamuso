const KEY = "guild_hall.keys";

export const ACTIONS = {
  up: { title: "위로", code: "KeyW" },
  down: { title: "아래로", code: "KeyS" },
  left: { title: "왼쪽으로", code: "KeyA" },
  right: { title: "오른쪽으로", code: "KeyD" },
  use: { title: "상호작용", code: "KeyE" },
  chat: { title: "채팅", code: "Enter" },
  run: { title: "뛰기", code: "KeyR" },
  study: { title: "공부 모드", code: "KeyF" },
  settings: { title: "설정", code: "KeyO" },
  shop: { title: "상점", code: "KeyB" },
  wardrobe: { title: "옷장", code: "KeyC" },
  channel: { title: "채널 변경", code: "KeyH" },
} as const;

export type Action = keyof typeof ACTIONS;
type Binds = Record<Action, string>;

export const ACTION_KEYS = Object.keys(ACTIONS) as Action[];
export const BODY_KEYS = ["up", "down", "left", "right", "use"] as const satisfies Action[];
export const MENU_KEYS = ["channel", "chat", "run", "study", "settings", "shop", "wardrobe"] as const satisfies Action[];
export type MenuKey = (typeof MENU_KEYS)[number];

export const isMenuKey = (action: Action): action is MenuKey => MENU_KEYS.some((key) => key === action);

const NAMES: Record<string, string> = {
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
const USABLE = /^(Key[A-Z]|Digit\d|Numpad\w+|Arrow\w+|Space|Enter|Backspace|Insert|Delete|Home|End|PageUp|PageDown|Minus|Equal|Bracket(Left|Right)|Backslash|Semicolon|Quote|Comma|Period|Slash|Backquote)$/;

export const isUsable = (code: string) => USABLE.test(code);
export const keyName = (code: string) => NAMES[code] ?? code.replace(/^(Key|Digit)/, "").replace(/^Numpad/, "Num ");

const fresh = () => Object.fromEntries(ACTION_KEYS.map((action) => [action, ACTIONS[action].code])) as Binds;

function recall(): Binds {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    const binds = fresh();
    const known = ACTION_KEYS.filter((action) => saved[action] !== undefined);
    const codes = new Set<unknown>(known.map((action) => saved[action]));
    const sound = [...codes].every((code) => typeof code === "string" && isUsable(code)) && codes.size === known.length;
    if (!sound) return fresh();
    for (const action of known) binds[action] = saved[action];
    for (const action of ACTION_KEYS.filter((each) => !known.includes(each))) {
      if (codes.has(binds[action])) binds[action] = Object.values(fresh()).find((code) => !codes.has(code))!;
      codes.add(binds[action]);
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
    return ACTION_KEYS.find((action) => this.binds[action] === code) ?? null;
  }

  bind(action: Action, code: string) {
    const loser = this.actionOf(code);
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
