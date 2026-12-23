const KEY = "guild_hall.options";

export const CHOICES = {
  beacons: {
    title: "화면 밖 게시판·안내원 표시",
    choices: [["on", "보기"], ["off", "숨기기"]],
  },
  bodies: {
    title: "충돌 영역",
    choices: [["off", "숨기기"], ["on", "보기"]],
  },
} as const;
export const LOUDEST = 10;

const USUAL = 5;

export type ChoiceKey = keyof typeof CHOICES;
export type Options = { [K in ChoiceKey]: (typeof CHOICES)[K]["choices"][number][0] } & { sound: number };
export type OptionKey = keyof Options;

const CHOICE_KEYS = Object.keys(CHOICES) as ChoiceKey[];

export function recallOptions(): Options {
  const options = { ...Object.fromEntries(CHOICE_KEYS.map((key) => [key, CHOICES[key].choices[0][0]])), sound: USUAL } as Options;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    for (const key of CHOICE_KEYS) {
      if (CHOICES[key].choices.some(([value]) => value === saved?.[key])) Object.assign(options, { [key]: saved[key] });
    }
    if (Number.isInteger(saved?.sound) && saved.sound >= 0 && saved.sound <= LOUDEST) options.sound = saved.sound;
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
