const KEY = "guild_hall.options";

export const OPTIONS = {
  beacons: {
    title: "화면 밖 게시판·안내원 표시",
    choices: [["on", "보기"], ["off", "숨기기"]],
  },
  bodies: {
    title: "충돌 영역",
    choices: [["off", "숨기기"], ["on", "보기"]],
  },
} as const;

export type OptionKey = keyof typeof OPTIONS;
export type Options = { [K in OptionKey]: (typeof OPTIONS)[K]["choices"][number][0] };

export const OPTION_KEYS = Object.keys(OPTIONS) as OptionKey[];

export function recallOptions(): Options {
  const options = Object.fromEntries(OPTION_KEYS.map((key) => [key, OPTIONS[key].choices[0][0]])) as Options;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    for (const key of OPTION_KEYS) {
      if (OPTIONS[key].choices.some(([value]) => value === saved?.[key])) Object.assign(options, { [key]: saved[key] });
    }
  } catch {
    return options;
  }
  return options;
}

export function keepOptions(options: Options) {
  try {
    localStorage.setItem(KEY, JSON.stringify(options));
    return true;
  } catch {
    return false;
  }
}
