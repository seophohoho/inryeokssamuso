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
export const VOLUMES = { master: "마스터 볼륨", sound: "배경음악", effect: "효과음" } as const;
export const LOUDEST = 10;

const USUAL = 5;

export type ChoiceKey = keyof typeof CHOICES;
export type VolumeKey = keyof typeof VOLUMES;
export type Options = { [K in ChoiceKey]: (typeof CHOICES)[K]["choices"][number][0] } & Record<VolumeKey, number>;
export type OptionKey = keyof Options;

const CHOICE_KEYS = Object.keys(CHOICES) as ChoiceKey[];
export const VOLUME_KEYS = Object.keys(VOLUMES) as VolumeKey[];

export const levelOf = (options: Options, key: Exclude<VolumeKey, "master">) => (options[key] * options.master) / LOUDEST;

const volumeOf = (value: unknown, usual: number) => (typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= LOUDEST ? value : usual);

export function recallOptions(): Options {
  const options = { ...Object.fromEntries(CHOICE_KEYS.map((key) => [key, CHOICES[key].choices[0][0]])), master: LOUDEST, sound: USUAL, effect: USUAL } as Options;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    for (const key of CHOICE_KEYS) {
      if (CHOICES[key].choices.some(([value]) => value === saved?.[key])) Object.assign(options, { [key]: saved[key] });
    }
    options.master = volumeOf(saved?.master, LOUDEST);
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
