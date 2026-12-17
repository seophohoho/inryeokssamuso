import { describeError } from "@/shared/api/errors";
import type { SampleGuild } from "../data/sample";
import { trouble, waiting } from "../ui/flow";
import { WIDE, type App, type Page, type WindowScene } from "../ui/window";

export const SPACE = 24;
export const SIDE = 330;
export const SHEET = WIDE - SIDE - SPACE;

export type Draw = (board: Board) => Page | Promise<Page>;

export class Board implements App {
  shell!: WindowScene;
  dirty = false;
  private trail: Draw[] = [];
  private page: Page | null = null;
  private turn = 0;
  private readonly kept = new Map<string, unknown>();

  constructor(
    private readonly title: string,
    private readonly home: Draw,
    readonly guild: SampleGuild,
  ) {}

  open(shell: WindowScene) {
    this.shell = shell;
    if (this.dirty && this.page) {
      shell.show(this.page);
      return;
    }
    shell.show({ title: this.title, calm: "", body: waiting });
    this.trail = [this.home];
    void this.render();
  }

  shut() {
    this.turn++;
  }

  remember<T>(key: string, fresh: () => T) {
    if (!this.kept.has(key)) this.kept.set(key, fresh());
    return this.kept.get(key) as T;
  }

  go(draw: Draw) {
    this.trail.push(draw);
    return this.render();
  }

  replace(draw: Draw) {
    this.trail.pop();
    return this.go(draw);
  }

  back() {
    this.trail.pop();
    return this.render();
  }

  redraw() {
    if (this.page) this.shell.show(this.page, this.shell.at);
  }

  async render(at = 0) {
    const turn = ++this.turn;
    try {
      const page = await this.trail[this.trail.length - 1](this);
      if (turn !== this.turn) return;
      this.lay(page, at);
    } catch (error) {
      if (turn !== this.turn) return;
      const { message } = describeError(error);
      if (this.trail.length > 1) {
        this.trail.pop();
        this.shell.say(message);
        return;
      }
      this.lay({ title: this.title, calm: "", body: (flow) => trouble(flow, message, "다시 시도", () => void this.render()) }, 0);
    }
  }

  async act(work: () => Promise<unknown>, done: string, next: () => Promise<unknown> = () => this.render(this.shell.at)) {
    const turn = this.turn;
    try {
      await work();
    } catch (error) {
      if (turn === this.turn) this.shell.say(describeError(error).message);
      return;
    }
    this.dirty = false;
    if (turn !== this.turn) return;
    await next();
    this.shell.say(done);
  }

  private lay(page: Page, at: number) {
    this.dirty = false;
    this.page = this.trail.length > 1 ? { ...page, back: () => void this.back() } : page;
    this.shell.show(this.page, at);
  }
}
