const BROWNS = ['#2e1d1f', '#563829', '#6e4a30', '#89603a', '#a67a49'];

export const NATURAL = BROWNS[2];

export function readHex(text) {
  const digits = /^#?([\da-f]{3}|[\da-f]{6})$/i.exec(String(text ?? '').trim())?.[1].toLowerCase();
  if (!digits) return null;
  return '#' + (digits.length === 3 ? digits.replace(/./g, '$&$&') : digits);
}

const split = hex => [1, 3, 5].map(at => parseInt(hex.slice(at, at + 2), 16));
const room = light => 1 - Math.abs(2 * light - 1);
const lightness = rgb => (Math.max(...rgb) + Math.min(...rgb)) / 510;

const STEPS = BROWNS.map(brown => lightness(split(brown)) - lightness(split(NATURAL)));
const DARKEST = -Math.min(...STEPS);
const LIGHTEST = 1 - Math.max(...STEPS);

function hueOf([r, g, b]) {
  const top = Math.max(r, g, b);
  const gap = top - Math.min(r, g, b);
  if (!gap) return 0;
  if (top === r) return ((g - b) / gap + 6) % 6 * 60;
  return (top === g ? (b - r) / gap + 2 : (r - g) / gap + 4) * 60;
}

function mix(hue, vivid, light) {
  const reach = vivid * room(light) / 2;
  return [0, 8, 4].map(shift => {
    const turn = (shift + hue / 30) % 12;
    return Math.round(255 * (light - reach * Math.max(-1, Math.min(turn - 3, 9 - turn, 1))));
  });
}

export function tones(color) {
  const rgb = split(color);
  const light = Math.min(LIGHTEST, Math.max(DARKEST, lightness(rgb)));
  const vivid = (Math.max(...rgb) - Math.min(...rgb)) / 255 / room(light);
  return STEPS.map(step => mix(hueOf(rgb), Math.min(1, vivid), light + step));
}

export function dye(image, color, x = 0, y = 0, width = image.width, height = image.height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const pen = canvas.getContext('2d', { willReadFrequently: true });
  pen.drawImage(image, x, y, width, height, 0, 0, width, height);
  const picture = pen.getImageData(0, 0, width, height);
  const { data } = picture;
  const fresh = tones(color);
  const swap = new Map(BROWNS.map((brown, i) => [parseInt(brown.slice(1), 16), fresh[i]]));
  for (let i = 0; i < data.length; i += 4) {
    const tone = data[i + 3] && swap.get(data[i] << 16 | data[i + 1] << 8 | data[i + 2]);
    if (tone) data.set(tone, i);
  }
  pen.putImageData(picture, 0, 0);
  return canvas;
}
