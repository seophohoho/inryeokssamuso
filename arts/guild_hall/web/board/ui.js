import { button, h, icon } from '../window/dom.js';
import { ME, TECHNOLOGIES } from './sample.js';

export { button, h, icon };

const SEATS = 8;

export const day = stamp => new Date(stamp).toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' });
export const isMe = user => user.user_id === ME.user_id;
export const callName = user => (isMe(user) ? `${user.nickname} (나)` : user.nickname);
export const techName = id => TECHNOLOGIES.find(t => t.id === id).name;

export const tags = names => h('ul', { class: 'tags' }, names.map(name => h('li', {}, name)));
export const row = (name, value) => [h('dt', {}, name), h('dd', {}, value)];
export const seal = () => h('img', { src: '../out/ui/seal.png', alt: '' });

export const tag = (name, onremove) => h('li', {}, name, button(icon('erase'), 'bare', onremove, { 'aria-label': `${name} 빼기` }));

export function choices(label, options, value, onchange) {
  const select = h('select', { 'aria-label': label, onchange: () => onchange(select.value) }, options.map(([key, text]) => h('option', { value: key }, text)));
  select.value = value;
  return select;
}

export function toggle(label, checked, onchange) {
  const box = h('input', { type: 'checkbox', checked, onchange: () => onchange(box.checked) });
  return h('label', { class: 'toggle' }, box, label);
}

export function seats({ accepted_count: taken, headcount }) {
  const drawn = headcount <= SEATS && Array.from({ length: headcount }, (_, n) => icon(n < taken ? 'seat full' : 'seat'));
  return h('span', { class: 'seats' }, drawn && h('span', { 'aria-hidden': 'true' }, drawn), `${taken}/${headcount}명`);
}

export function tagBox({ id, values, known, strict, hint }) {
  const list = h('ul', { class: 'tags' });
  const input = h('input', { id, list: `${id}-known`, placeholder: hint, autocomplete: 'off', 'aria-describedby': `${id}-wrong` });
  const wrong = h('p', { class: 'wrong', id: `${id}-wrong` });
  const node = h('div', { class: 'tag-box' }, list, input, h('datalist', { id: `${id}-known` }, known.map(name => h('option', { value: name }))), wrong);

  const draw = () => {
    list.hidden = !values.length;
    list.replaceChildren(...values.map(name => tag(name, () => {
      values.splice(values.indexOf(name), 1);
      draw();
      input.focus();
    })));
  };

  const commit = () => {
    const text = input.value.trim();
    const match = known.find(name => name.toLowerCase() === text.toLowerCase());
    const missing = strict && text && !match;
    wrong.textContent = missing ? '목록에 없는 기술입니다. 목록에서 골라 주세요.' : '';
    input.toggleAttribute('aria-invalid', Boolean(missing));
    if (missing) return false;
    const name = match ?? text;
    if (name && !values.includes(name)) values.push(name);
    input.value = '';
    draw();
    return true;
  };

  input.addEventListener('keydown', event => {
    if (event.key !== 'Enter' || event.isComposing) return;
    event.preventDefault();
    commit();
  });
  input.addEventListener('input', event => {
    if (!event.inputType || event.inputType === 'insertReplacementText') commit();
  });
  draw();
  return { node, input, commit };
}
