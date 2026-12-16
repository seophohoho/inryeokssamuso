import { TECHNOLOGIES } from './sample.js';
import { button, choices, h, tag, techName } from './ui.js';

const SIZE = 6;

export function browse({ search, fresh, hint, filters, sorts, load, card, none, chips = () => [], action }) {
  const picked = h('ul', { class: 'tags picked' });
  const notices = h('ul', { class: 'notices' });
  const pager = h('nav', { class: 'pager', 'aria-label': '쪽 넘기기' });
  let turn = 0;

  const word = h('input', { type: 'search', placeholder: hint, 'aria-label': '검색어' });
  const sort = choices('정렬', sorts, search.sort, value => set('sort', value));
  const tech = 'technology_ids' in search && choices('기술', [['', '기술 추가'], ...TECHNOLOGIES.map(t => [t.id, t.name])], '', id => {
    tech.value = '';
    if (id && !search.technology_ids.includes(id)) set('technology_ids', [...search.technology_ids, id]);
  });

  function set(key, value) {
    search[key] = value;
    search.page = 1;
    return fill();
  }

  function settle() {
    word.value = search.keyword;
    const relevance = [...sort.options].find(option => option.value === 'relevance');
    if (relevance) {
      relevance.disabled = !search.keyword;
      if (relevance.disabled && search.sort === 'relevance') search.sort = 'latest';
    }
    sort.value = search.sort;
    const techs = (search.technology_ids ?? []).map(id => tag(techName(id), () => set('technology_ids', search.technology_ids.filter(other => other !== id))));
    const all = [...chips(set), ...techs];
    picked.hidden = !all.length;
    picked.replaceChildren(...all);
  }

  const turnPage = page => {
    search.page = page;
    return fill();
  };

  const note = (text, ...more) => h('li', { class: 'empty paper' }, h('p', {}, text), more);

  async function fill() {
    const now = ++turn;
    settle();
    try {
      const { items, total } = await load({ ...search, size: SIZE });
      if (now !== turn) return;
      const pages = Math.ceil(total / SIZE);
      if (pages && search.page > pages) return turnPage(pages);
      notices.replaceChildren(...items.length ? items.map(card) : [note(none, button('조건 지우기', 'wood', () => {
        Object.assign(search, fresh());
        redraw();
      }))]);
      pager.hidden = pages < 2;
      pager.replaceChildren(...Array.from({ length: pages }, (_, n) => button(String(n + 1), 'wood', () => turnPage(n + 1), { 'aria-current': n + 1 === search.page && 'page', 'aria-label': `${n + 1}쪽` })));
    } catch (error) {
      if (!error.code) throw error;
      if (now !== turn) return;
      notices.replaceChildren(note(error.message));
      pager.hidden = true;
    }
  }

  const tools = h('div', { class: 'tools' });

  function redraw() {
    const form = h('form', {
      role: 'search',
      onsubmit: event => {
        event.preventDefault();
        set('keyword', word.value.trim());
      },
    }, h('div', { class: 'word' }, word, h('button', { class: 'wood' }, '검색')), filters(set), tech, sort);
    tools.replaceChildren(form, ...action ? [action] : []);
    return fill();
  }

  return redraw().then(() => [tools, picked, notices, pager]);
}
