import { asset } from '../room.js';
import { button, h, icon } from '../window/dom.js';
import { Window } from '../window/window.js';
import { dye, NATURAL, readHex } from './dye.js';
import { wearName } from './names.js';
import { BY_BODY, fitting, keep, layers, recall, same, SLOTS, starter } from './outfit.js';

const CROP = { body: [8, 0, 32], hair: [8, 1, 32], hat: [8, 0, 32], glasses: [8, 4, 32], top: [8, 19, 32], bottom: [8, 31, 32], shoes: [16, 43, 16] };
const HEAD = ['hair', 'hat', 'glasses'];
const pictures = new Map();

function picture(file) {
  if (!pictures.has(file)) {
    const image = new Image();
    image.src = asset(file);
    pictures.set(file, image.decode().then(() => image, () => null));
  }
  return pictures.get(file);
}

async function paint(canvas, pieces, x, y) {
  const wanted = canvas.wanted = JSON.stringify([pieces, x, y]);
  const images = await Promise.all(pieces.map(({ file }) => picture(file)));
  if (canvas.wanted !== wanted) return;
  const pen = canvas.getContext('2d');
  const { width: w, height: t } = canvas;
  pen.clearRect(0, 0, w, t);
  images.forEach((image, i) => {
    if (!image) return;
    const { color } = pieces[i];
    if (color) pen.drawImage(dye(image, color, x, y, w, t), 0, 0);
    else pen.drawImage(image, x, y, w, t, 0, 0, w, t);
  });
}

export class Wardrobe extends Window {
  constructor(closet, onwear) {
    super('wardrobe', '입기를 눌러야 갈아입습니다. 옷차림은 이 브라우저에만 저장됩니다.');
    this.closet = closet;
    this.onwear = onwear;
    this.worn = recall(closet);
    this.slot = 'top';
  }

  show() {
    const { frame_width: width, frame_height: height } = this.closet.characters[0];
    this.trying = { ...this.worn };
    this.tried = {};
    this.side = 0;
    this.glass = h('canvas', { width, height, role: 'img', 'aria-label': '거울에 비친 모습' });
    this.tabs = h('nav', { class: 'tabs', 'aria-label': '부위' }, Object.entries(SLOTS).map(([slot, { title }]) => button(title, 'wood', () => this.open(slot), { 'data-slot': slot })));
    this.swatch = h('input', { type: 'color', 'aria-label': '머리색 고르기', oninput: () => this.tint(this.swatch.value) });
    this.code = h('input', { type: 'text', 'aria-label': '머리색 hex 코드', maxlength: 7, spellcheck: 'false', autocomplete: 'off', oninput: () => this.type(), onchange: () => this.settle() });
    this.natural = button('원래 색', 'wood', () => this.tint(null));
    this.dyes = h('div', { class: 'dyes' }, h('span', {}, '머리색'), this.swatch, this.code, this.natural);
    this.shelf = h('ul', { class: 'shelf' });
    this.wearing = button('입기', 'red', () => this.wear());
    this.undoing = button('되돌리기', 'wood', () => {
      this.trying = { ...this.worn };
      this.tried = {};
      this.open(this.slot);
    });
    this.dialog.showModal();
    this.lay({
      name: 'closet',
      title: '옷장',
      body: [
        h('section', { class: 'dressing' },
          h('div', { class: 'mirror' }, this.glass),
          h('div', { class: 'buttons' },
            button(icon('back'), 'wood', () => this.rotate(1), { 'aria-label': '왼쪽으로 돌리기' }),
            h('span', {}, '돌려 보기'),
            button(icon('next'), 'wood', () => this.rotate(-1), { 'aria-label': '오른쪽으로 돌리기' })),
          h('div', { class: 'buttons' }, this.wearing, this.undoing)),
        h('section', { class: 'rack' }, this.tabs, this.dyes, this.shelf),
      ],
    });
    this.open(this.slot);
  }

  rotate(step) {
    const { length } = this.closet.characters[0].directions;
    this.side = (this.side + step + length) % length;
    this.reflect();
  }

  open(slot) {
    if (slot !== this.slot) this.shelf.scrollTop = 0;
    this.slot = slot;
    this.dyes.hidden = slot !== 'hair';
    const { bare } = SLOTS[slot];
    const items = fitting(this.closet, slot, this.trying.body);
    this.shelf.replaceChildren(...[...bare ? [{ name: null }] : [], ...items].map(({ name }) => this.cubby(slot, name)));
    this.reflect();
  }

  cubby(slot, name) {
    const [x, y, size] = CROP[slot];
    const canvas = h('canvas', { width: size, height: size, 'aria-hidden': 'true' });
    const alone = slot === 'body' ? { body: name, ...starter(this.closet, name) } : { [slot]: name };
    const stand = slot === 'body' ? [] : [{ file: `out/ui/${HEAD.includes(slot) ? 'cloth' : 'wood'}_${this.trying.body}.png` }];
    const draw = () => paint(canvas, [...stand, ...layers(this.closet, { ...alone, hair_color: this.trying.hair_color })], x, y);
    draw();
    const label = name ? wearName(slot, name) : SLOTS[slot].bare;
    const choice = button([canvas, h('span', {}, label)], 'cubby', () => this.pick(slot, name));
    choice.item = name;
    choice.draw = draw;
    return h('li', {}, choice);
  }

  pick(slot, name) {
    if (slot === 'body' && name !== this.trying.body) {
      this.tried[this.trying.body] = Object.fromEntries(BY_BODY.map(key => [key, this.trying[key]]));
      Object.assign(this.trying, this.tried[name] ?? starter(this.closet, name));
    }
    this.trying[slot] = name;
    this.reflect();
  }

  tint(color) {
    this.trying.hair_color = color;
    for (const choice of this.shelf.querySelectorAll('button')) choice.draw();
    this.reflect();
  }

  type() {
    const color = readHex(this.code.value);
    this.code.toggleAttribute('aria-invalid', !color);
    if (color) this.tint(color);
  }

  settle() {
    if (!readHex(this.code.value)) this.say('머리색은 #ff8ad1처럼 적어 주세요.');
    this.spell();
  }

  spell() {
    this.code.value = this.trying.hair_color ?? NATURAL;
    this.code.removeAttribute('aria-invalid');
  }

  reflect() {
    const { trying, closet, slot } = this;
    paint(this.glass, layers(closet, trying), 0, this.side * this.glass.height);
    for (const tab of this.tabs.children) tab.setAttribute('aria-pressed', String(tab.dataset.slot === slot));
    for (const choice of this.shelf.querySelectorAll('button')) choice.setAttribute('aria-pressed', String(choice.item === trying[slot]));
    this.swatch.value = trying.hair_color ?? NATURAL;
    if (document.activeElement !== this.code) this.spell();
    this.swatch.disabled = this.code.disabled = !trying.hair;
    this.natural.disabled = !trying.hair || !trying.hair_color;
    this.wearing.disabled = this.undoing.disabled = same(trying, this.worn);
  }

  wear() {
    this.worn = { ...this.trying };
    this.onwear(this.worn);
    if (keep(this.worn)) {
      this.close();
      return;
    }
    this.reflect();
    this.say('갈아입었지만 저장하지 못했습니다. 새로고침하면 처음 옷으로 돌아갑니다.');
  }
}
