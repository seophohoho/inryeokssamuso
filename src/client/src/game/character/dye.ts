type Rgb = [number, number, number];

export interface Shades {
  natural: string;
  inks: number[];
  tones: (color: string) => Rgb[];
}

export interface Tint {
  shades: Shades;
  color: string;
}

export function readHex(text: unknown) {
  const digits = /^#?([\da-f]{3}|[\da-f]{6})$/i.exec(String(text ?? "").trim())?.[1].toLowerCase();
  if (!digits) return null;
  return "#" + (digits.length === 3 ? digits.replace(/./g, "$&$&") : digits);
}

const split = (hex: string) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16)) as Rgb;
const room = (light: number) => 1 - Math.abs(2 * light - 1);
const lightness = (rgb: Rgb) => (Math.max(...rgb) + Math.min(...rgb)) / 510;

function hueOf([r, g, b]: Rgb) {
  const top = Math.max(r, g, b);
  const gap = top - Math.min(r, g, b);
  if (!gap) return 0;
  if (top === r) return (((g - b) / gap + 6) % 6) * 60;
  return (top === g ? (b - r) / gap + 2 : (r - g) / gap + 4) * 60;
}

function mix(hue: number, vivid: number, light: number) {
  const reach = (vivid * room(light)) / 2;
  return [0, 8, 4].map((shift) => {
    const turn = (shift + hue / 30) % 12;
    return Math.round(255 * (light - reach * Math.max(-1, Math.min(turn - 3, 9 - turn, 1))));
  }) as Rgb;
}

function lit(rgb: Rgb, darkest: number, lightest: number) {
  const light = Math.min(lightest, Math.max(darkest, lightness(rgb)));
  return { hue: hueOf(rgb), vivid: Math.min(1, (Math.max(...rgb) - Math.min(...rgb)) / 255 / room(light) || 0), light };
}

const inkOf = (hex: string) => parseInt(hex.slice(1), 16);

function stepped(drawn: string[], natural: string): Shades {
  const steps = drawn.map((ink) => lightness(split(ink)) - lightness(split(natural)));
  const tones = (color: string) => {
    const { hue, vivid, light } = lit(split(color), -Math.min(...steps), 1 - Math.max(...steps));
    return steps.map((step) => mix(hue, vivid, light + step));
  };
  return { natural, inks: drawn.map(inkOf), tones };
}

function scaled(drawn: string[], natural: string, darkest: number): Shades {
  const base = split(natural);
  const rates = drawn.map((ink) => split(ink).map((part, i) => part / base[i]));
  const tones = (color: string) => {
    const { hue, vivid, light } = lit(split(color), darkest, 1);
    const rgb = mix(hue, vivid, light);
    return rates.map((rate) => rate.map((each, i) => Math.min(255, Math.round(rgb[i] * each))) as Rgb);
  };
  return { natural, inks: drawn.map(inkOf), tones };
}

export const HAIR = stepped(["#2e1d1f", "#563829", "#6e4a30", "#89603a", "#a67a49"], "#6e4a30");
export const SKIN = scaled(["#925a44", "#bd7f5d", "#dea57c", "#f1c69d"], "#dea57c", 0.18);
export const PAINT = stepped(["#1c3296", "#2f5bea", "#4882ff"], "#4882ff");

export function toHsv(color: string) {
  const rgb = split(color);
  const top = Math.max(...rgb);
  return { hue: hueOf(rgb), vivid: top ? (top - Math.min(...rgb)) / top : 0, bright: top / 255 };
}

export function fromHsv({ hue, vivid, bright }: { hue: number; vivid: number; bright: number }) {
  const parts = [5, 3, 1].map((shift) => {
    const turn = (shift + hue / 60) % 6;
    return Math.round(255 * bright * (1 - vivid * Math.max(0, Math.min(turn, 4 - turn, 1))));
  });
  return "#" + parts.map((part) => part.toString(16).padStart(2, "0")).join("");
}

export function dyeOnto(pen: CanvasRenderingContext2D, image: CanvasImageSource, tint: Tint | null) {
  const { width, height } = pen.canvas;
  pen.clearRect(0, 0, width, height);
  pen.drawImage(image, 0, 0);
  if (!tint) return;
  const picture = pen.getImageData(0, 0, width, height);
  const { data } = picture;
  const fresh = tint.shades.tones(tint.color);
  const swap = new Map(tint.shades.inks.map((ink, i) => [ink, fresh[i]]));
  for (let i = 0; i < data.length; i += 4) {
    const tone = data[i + 3] && swap.get((data[i] << 16) | (data[i + 1] << 8) | data[i + 2]);
    if (tone) data.set(tone, i);
  }
  pen.putImageData(picture, 0, 0);
}
