type Rgb = [number, number, number];

const BROWNS = ["#2e1d1f", "#563829", "#6e4a30", "#89603a", "#a67a49"];

export const NATURAL = BROWNS[2];

export function readHex(text: unknown) {
  const digits = /^#?([\da-f]{3}|[\da-f]{6})$/i.exec(String(text ?? "").trim())?.[1].toLowerCase();
  if (!digits) return null;
  return "#" + (digits.length === 3 ? digits.replace(/./g, "$&$&") : digits);
}

const split = (hex: string) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16)) as Rgb;
const room = (light: number) => 1 - Math.abs(2 * light - 1);
const lightness = (rgb: Rgb) => (Math.max(...rgb) + Math.min(...rgb)) / 510;

const STEPS = BROWNS.map((brown) => lightness(split(brown)) - lightness(split(NATURAL)));
const DARKEST = -Math.min(...STEPS);
const LIGHTEST = 1 - Math.max(...STEPS);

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

function tones(color: string) {
  const rgb = split(color);
  const light = Math.min(LIGHTEST, Math.max(DARKEST, lightness(rgb)));
  const vivid = (Math.max(...rgb) - Math.min(...rgb)) / 255 / room(light);
  return STEPS.map((step) => mix(hueOf(rgb), Math.min(1, vivid), light + step));
}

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

export function dyeOnto(pen: CanvasRenderingContext2D, image: CanvasImageSource, color: string | null) {
  const { width, height } = pen.canvas;
  pen.clearRect(0, 0, width, height);
  pen.drawImage(image, 0, 0);
  if (!color) return;
  const picture = pen.getImageData(0, 0, width, height);
  const { data } = picture;
  const fresh = tones(color);
  const swap = new Map(BROWNS.map((brown, i) => [parseInt(brown.slice(1), 16), fresh[i]]));
  for (let i = 0; i < data.length; i += 4) {
    const tone = data[i + 3] && swap.get((data[i] << 16) | (data[i + 1] << 8) | data[i + 2]);
    if (tone) data.set(tone, i);
  }
  pen.putImageData(picture, 0, 0);
}
