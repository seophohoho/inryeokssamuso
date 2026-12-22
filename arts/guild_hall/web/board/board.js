import { contestList } from './contests.js';
import { postList } from './posts.js';
import { studentList } from './students.js';
import { button, h, icon } from './ui.js';
import { Window } from '../window/window.js';

const HOME = { recruitment_board: postList, contest_board: contestList, student_board: studentList };

export const FACILITIES = { recruitment_board: '팀원 모집 게시판', contest_board: '공모전 게시판', student_board: '교육생 목록 게시판' };

export class Board extends Window {
  constructor() {
    super('board', '견본 데이터입니다. 새로고침하면 처음으로 돌아갑니다.');
    this.facility = null;
    this.trail = [];
    this.turn = 0;
    this.dirty = false;
    this.drafts = new Map();
    this.searches = new Map();
  }

  show(facility) {
    this.dialog.showModal();
    if (this.dirty && this.facility === facility) return;
    if (this.dirty) this.drafts.set(this.facility, { trail: this.trail, title: this.title.textContent, name: this.main.className, body: [...this.main.childNodes] });
    const draft = this.drafts.get(facility);
    this.drafts.delete(facility);
    this.facility = facility;
    this.trail = draft?.trail ?? [];
    if (draft) {
      this.turn++;
      this.lay(draft);
      this.dirty = true;
    } else {
      this.go(HOME[facility]);
    }
  }

  remember(key, fresh) {
    if (!this.searches.has(key)) this.searches.set(key, fresh());
    return this.searches.get(key);
  }

  go(draw, ...args) {
    this.trail.push({ draw, args });
    return this.render();
  }

  replace(draw, ...args) {
    this.trail.pop();
    return this.go(draw, ...args);
  }

  back() {
    this.trail.pop();
    return this.render();
  }

  async render() {
    const turn = ++this.turn;
    const { draw, args } = this.trail.at(-1);
    try {
      const { name, title, body } = await draw(this, ...args);
      if (turn !== this.turn) return;
      const back = this.trail.length > 1 && h('div', { class: 'tools' }, button([icon('back'), '뒤로'], 'wood', () => this.back()));
      this.lay({ name, title, body: [back, ...body].filter(Boolean) });
    } catch (error) {
      if (!error.code) throw error;
      if (turn !== this.turn) return;
      if (this.trail.length > 1) await this.back();
      this.say(error.message);
    }
  }

  lay(page) {
    this.dirty = false;
    super.lay(page);
  }

  async act(work, done, next = () => this.render()) {
    try {
      await work();
    } catch (error) {
      if (!error.code) throw error;
      this.say(error.message);
      return;
    }
    await next();
    this.say(done);
  }
}
