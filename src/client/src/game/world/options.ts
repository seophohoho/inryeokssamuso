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
export const VOLUMES = {
  sound: { title: "연출 소리", words: "뽑기와 교육생 소개 연출에서 나는 소리입니다." },
  effect: { title: "효과음", words: "버튼과 사물을 누를 때, 안내원이 말할 때 나는 소리입니다." },
} as const;
export const LOUDEST = 10;

const USUAL = 5;

export type ChoiceKey = keyof typeof CHOICES;
export type VolumeKey = keyof typeof VOLUMES;
export type Options = { [K in ChoiceKey]: (typeof CHOICES)[K]["choices"][number][0] } & Record<VolumeKey, number>;
export type OptionKey = keyof Options;

const CHOICE_KEYS = Object.keys(CHOICES) as ChoiceKey[];
export const VOLUME_KEYS = Object.keys(VOLUMES) as VolumeKey[];

const volumeOf = (value: unknown, usual: number) => (typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= LOUDEST ? value : usual);

export function recallOptions(): Options {
  const options = { ...Object.fromEntries(CHOICE_KEYS.map((key) => [key, CHOICES[key].choices[0][0]])), sound: USUAL, effect: USUAL } as Options;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    for (const key of CHOICE_KEYS) {
      if (CHOICES[key].choices.some(([value]) => value === saved?.[key])) Object.assign(options, { [key]: saved[key] });
    }
    options.sound = volumeOf(saved?.sound, USUAL);
    options.effect = volumeOf(saved?.effect, options.sound);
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
