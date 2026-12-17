const SPARE = '"Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif';

export const INK = "#21151a";
export const SOFT = "#40291f";
export const PARCHMENT = "#e0cca0";
export const DUST = "#c0a779";
export const BARK = "#6e4a30";
export const LINEN = "#dbcdb8";
export const FADED = "#8a6f52";
export const CREAM = "#f2f4f0";
export const EDGE = "#141414";
export const ACCENT = "#1c3296";
export const WINE = "#61202b";
export const DARK = 0x2e1d1f;
export const IVORY = 0xf1e8d8;
export const RIM = 0x6e4a30;
export const BLUE = 0x2f5bea;
export const PALE = 0xd6deee;
export const SHADE = 0x21151a;
export const TRACK = 0xdbcdb8;

export const SIZE = { small: 20, body: 24, title: 36 } as const;

export function fontOf(size: number, bold = false) {
  const name = size === SIZE.small ? "Galmuri9" : bold ? "Galmuri11-Bold" : "Galmuri11";
  return `${name}, ${SPARE}`;
}

export const ceil3 = (value: number) => Math.ceil(value / 3) * 3;
