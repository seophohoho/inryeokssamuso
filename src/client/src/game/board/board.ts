import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import type { Guild } from "../data/guild";
import { trouble, waiting } from "../ui/flow";
import type { App, Page, WindowScene } from "../ui/window";

export const SPACE = 24;

export type Shell = Pick<WindowScene, "show" | "say" | "place" | "at">;
export type Wrong = Record<string, string[]>;
export interface Poll {
  done: () => Promise<boolean>;
  every: number;
  limit: number;
}
export type Leaf = Page & { poll?: Poll };
export type Draw = (board: Board) => Leaf | Promise<Leaf>;

export class Board implements App {
  shell!: Shell;
  dirty = false;
  private trail: Draw[] = [];
  private page: Page | null = null;
  private turn = 0;
  private readonly kept = new Map<string, unknown>();
  private readonly fetched = new Map<string, Promise<unknown>>();

  constructor(
    private readonly title: string,
    private readonly home: Draw,
    readonly guild: Guild,
  ) {}

  open(shell: Shell) {
    this.shell = shell;
    if (this.dirty && this.page) {
      shell.show(this.page);
      return;
    }
    this.fetched.clear();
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

  once<T>(key: string, load: () => Promise<T>) {
    let found = this.fetched.get(key) as Promise<T> | undefined;
    if (!found) {
      found = load();
      found.catch(() => this.fetched.delete(key));
      this.fetched.set(key, found);
    }
    return found;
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

  watch() {
    const turn = this.turn;
    return () => turn === this.turn;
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

  async act<T>(work: () => Promise<T>, done: string | ((result: T) => string), next: () => Promise<unknown> = () => this.render(this.shell.at), refuse?: (wrong: Wrong) => void) {
    const turn = this.turn;
    let result: T;
    try {
      result = await work();
    } catch (error) {
      refuse?.((error instanceof ApiRequestError && error.body.fields) || {});
      if (turn !== this.turn) return;
      this.redraw();
      this.shell.say(describeError(error).message);
      return;
    }
    this.dirty = false;
    if (turn !== this.turn) return;
    await next();
    this.shell.say(typeof done === "string" ? done : done(result));
  }

  private lay(page: Leaf, at: number) {
    this.dirty = false;
    this.page = this.trail.length > 1 ? { ...page, back: () => void this.back() } : page;
    this.shell.show(this.page, at);
    if (page.poll) this.follow(page.poll);
  }

  private follow({ done, every, limit }: Poll) {
    const turn = this.turn;
    const until = Date.now() + limit;
    const check = async () => {
      if (turn !== this.turn) return;
      const finished = await done().catch(() => false);
      if (turn !== this.turn) return;
      if (finished) return void this.render(this.shell.at);
      if (Date.now() + every <= until) window.setTimeout(() => void check(), every);
    };
    window.setTimeout(() => void check(), every);
  }
}
