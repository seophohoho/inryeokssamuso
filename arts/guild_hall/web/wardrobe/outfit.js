import { readHex } from './dye.js';

const KEY = 'guild_hall.look';
const ORDER = ['body', 'shoes', 'bottom', 'top', 'glasses', 'hair', 'hat'];

export const SLOTS = {
  body: { title: '몸', list: 'characters' },
  hair: { title: '머리', list: 'hairs', bare: '민머리' },
  hat: { title: '모자', list: 'hats', bare: '안 씀' },
  glasses: { title: '안경', list: 'glasses', bare: '안 씀' },
  top: { title: '윗옷', list: 'tops' },
  bottom: { title: '아래옷', list: 'bottoms' },
  shoes: { title: '신발', list: 'shoes', bare: '맨발' },
};
export const BY_BODY = ['hair', 'top', 'bottom', 'shoes'];

const fits = (item, body) => (item.bodies ?? [item.body ?? body]).includes(body);

export const fitting = (closet, slot, body) => closet[SLOTS[slot].list].filter(item => fits(item, body));

export const starter = (closet, body) => Object.fromEntries(BY_BODY.map(slot => [slot, fitting(closet, slot, body)[0]?.name ?? null]));

export const same = (a, b) => [...Object.keys(SLOTS), 'hair_color'].every(key => a[key] === b[key]);

export function mend(closet, saved) {
  const body = (closet.characters.find(c => c.name === saved?.body) ?? closet.characters[0]).name;
  const look = { body, hat: null, glasses: null, hair_color: readHex(saved?.hair_color), ...starter(closet, body) };
  for (const slot of ORDER.slice(1)) {
    const name = saved?.[slot];
    const known = fitting(closet, slot, body).some(item => item.name === name);
    if (known || (name === null && SLOTS[slot].bare)) look[slot] = name;
  }
  return look;
}

export function layers(closet, look) {
  return ORDER.flatMap(slot => {
    const item = closet[SLOTS[slot].list].find(q => q.name === look[slot]);
    if (!item) return [];
    if (slot !== 'hair') return [{ file: item.file, color: null }];
    return [{ file: look.hat ? item.hat_file ?? item.file : item.file, color: look.hair_color ?? null }];
  });
}

export function recall(closet) {
  try {
    return mend(closet, JSON.parse(localStorage.getItem(KEY)));
  } catch {
    return mend(closet, null);
  }
}

export function keep(look) {
  try {
    localStorage.setItem(KEY, JSON.stringify(look));
    return true;
  } catch {
    return false;
  }
}
