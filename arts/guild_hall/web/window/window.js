import { h } from './dom.js';

export class Window {
  constructor(id, calm) {
    this.calm = calm;
    this.title = h('h1', { id: `${id}-title` });
    this.main = h('main', { tabindex: -1, autofocus: true });
    this.note = h('p', { role: 'status' });
    this.dialog = h('dialog', { id, class: 'window', 'aria-labelledby': `${id}-title` },
      h('header', {}, this.title, h('button', { type: 'button', class: 'shut', 'aria-label': '닫기', onclick: () => this.close() })),
      this.main,
      h('footer', {}, this.note));
    this.dialog.addEventListener('pointerdown', event => {
      if (event.target !== this.dialog) return;
      const { left, right, top, bottom } = this.dialog.getBoundingClientRect();
      const { clientX: x, clientY: y } = event;
      if (x < left || x > right || y < top || y > bottom) this.close();
    });
    document.body.append(this.dialog);
    this.hush();
  }

  get isOpen() {
    return this.dialog.open;
  }

  close() {
    this.dialog.close();
  }

  lay({ name, title, body }) {
    this.hush();
    this.title.textContent = title;
    this.main.className = name;
    this.main.replaceChildren(...body);
    this.main.scrollTop = 0;
    this.main.focus();
  }

  say(text) {
    clearTimeout(this.quiet);
    this.note.textContent = text;
    this.note.className = 'fresh';
    this.quiet = setTimeout(() => this.hush(), 5000);
  }

  hush() {
    clearTimeout(this.quiet);
    this.note.textContent = this.calm;
    this.note.className = '';
  }
}
