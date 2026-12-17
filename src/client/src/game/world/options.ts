const KEY = "guild_hall.options";

export const OPTIONS = {
  hover: {
    title: "멀리서 호버하면",
    choices: [["use", "켜지고 작동도 함"], ["near", "가까울 때만 켜짐"], ["color", "노란색으로만 켜짐"]],
  },
  target: {
    title: "여러 개가 켜지면 키는",
    choices: [["nearest", "가장 가까운 것"], ["facing", "바라보는 쪽"], ["mouse", "마우스로 가리킨 것"]],
  },
  bodies: {
    title: "충돌 영역",
    choices: [["off", "숨기기"], ["on", "보기"]],
  },
  map: {
    title: "맵",
    choices: [["guild_hall_example", "예시 배치"], ["guild_hall_empty", "빈 방"]],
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
