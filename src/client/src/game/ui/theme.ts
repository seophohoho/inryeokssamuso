const SPARE = '"Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif';

export const INK = "#21151a";
export const SOFT = "#40291f";
export const PARCHMENT = "#e0cca0";
export const DUST = "#c0a779";
export const FADED = "#8a6f52";
export const CREAM = "#fff3cc";
export const EDGE = "#141414";
export const EMBER = "#61312b";
export const WINE = "#61202b";
export const DARK = 0x2e1d1f;
export const SHADE = 0x21151a;
export const TRACK = 0xc0a779;

export const SIZE = { small: 20, body: 24, title: 36 } as const;

export function fontOf(size: number, bold = false) {
  const name = size === SIZE.small ? "Galmuri9" : bold ? "Galmuri11-Bold" : "Galmuri11";
  return `${name}, ${SPARE}`;
}

export const ceil3 = (value: number) => Math.ceil(value / 3) * 3;
