import type * as Phaser from "phaser";
import { describeError } from "@/shared/api/errors";
import type { Found } from "../data/server";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { paper, trouble as stuck, type Flow, type Node } from "../ui/flow";
import { Select, Tag } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { onTap } from "../ui/tap";
import { ACCENT, INK, SIZE } from "../ui/theme";
import { WIDE, type Page } from "../ui/window";
import { SPACE, type Board } from "./board";

export const SIX = 6;

const COLUMNS = 2;
const GAP = 18;
const CARD = (WIDE - GAP) / COLUMNS;
const NUMBERS = 5;

interface Search {
  keyword: string;
  sort: string;
  page: number;
  size: number;
}

export interface Card {
  title: string;
  old: boolean;
  open: () => void;
  fill: (flow: Flow) => void;
}

interface Tools<S extends Search> {
  fresh: () => S;
  hint: string;
  filters: (scene: Phaser.Scene, set: Set<S>, sort: Node) => Node[];
  chips?: (set: Set<S>) => { name: string; erase: () => void }[];
  sorts: Option[];
  action?: { label: string; done: () => void };
}

interface Browse<S extends Search, T> {
  search: S;
  load: (search: S) => Promise<Found<T>>;
  card: (scene: Phaser.Scene, item: T) => Card;
  none: string;
  tools?: Tools<S>;
}

export type Set<S> = <K extends keyof S>(key: K, value: S[K]) => void;

export function notice(scene: Phaser.Scene, look: string, { title, open, fill }: Card) {
  let name!: Phaser.GameObjects.Text;
  const { box, skin } = paper(scene, look, CARD, 21, (flow) => {
    name = flow.text(title, { size: SIZE.body, bold: true, spacing: 4 });
    fill(flow);
  });
  onTap(skin, open);
  skin.on("pointerover", () => {
    name.setColor(ACCENT);
    skin.dress(look + "_hover");
  });
  skin.on("pointerout", () => {
    name.setColor(INK);
    skin.dress(look);
  });
  return { box, skin };
}

export async function browse<S extends Search, T>(board: Board, options: Browse<S, T>): Promise<Pick<Page, "head" | "body" | "foot">> {
  const { search, load, card, none, tools } = options;
  let typed = search.keyword;

  const refill = () => void board.render();
  const set: Set<S> = (key, value) => {
    search.keyword = typed.trim();
    search[key] = value;
    if (key !== "page") search.page = 1;
    refill();
  };
  if (tools && search.sort === "relevance" && !search.keyword) search.sort = tools.sorts[0][0];

  let found: Found<T> | null = null;
  let trouble = "";
  try {
    found = await load(search);
    const pages = Math.ceil(found.total / search.size);
    if (pages && search.page > pages) {
      search.page = pages;
      found = await load(search);
    }
  } catch (error) {
    trouble = describeError(error).message;
  }

  const bar = ({ hint, filters, chips = () => [], sorts, action }: Tools<S>) => (flow: Flow) => {
    const { scene } = flow;
    const look = (words: string) => set("keyword", words.trim());
    const button = action && new Button(scene, action.label, action.done, { icon: "plus", look: "main" });
    const find = new Button(scene, "검색", () => look(typed));
    const room = WIDE - find.width - SPACE / 2 - (button ? button.width + SPACE : 0);
    const field = new Field(scene, { width: Math.min(room, 720), hint, icon: "search", value: typed, max: 100, onChange: (words) => (typed = words), onEnter: look });
    flow.row([field, find]);
    if (button) flow.box.add(button.setPosition(flow.x + WIDE - button.width, field.y));

    const sortable = sorts.filter(([key]) => key !== "relevance" || search.keyword);
    const sort = new Select(scene, board.shell.place, sortable, search.sort, (value) => set("sort", value), { width: 195 });
    flow.row(filters(scene, set, sort), { gap: 9, space: 9 });
    const picked = chips(set);
    if (picked.length) flow.row(picked.map(({ name, erase }) => new Tag(scene, name, erase)), { gap: 12, space: 9, line: 9 });
  };

  const head = tools && bar(tools);

  const body = (flow: Flow) => {
    const { scene } = flow;
    if (!found) return stuck(flow, trouble, "다시 시도", refill);
    if (!found.items.length) {
      return stuck(flow, none, tools ? "조건 지우기" : "다시 불러오기", () => {
        if (tools) Object.assign(search, tools.fresh());
        refill();
      });
    }
    for (let row = 0; row < found.items.length; row += COLUMNS) {
      const cards = found.items.slice(row, row + COLUMNS).map((item) => {
        const made = card(scene, item);
        return notice(scene, made.old ? "card_old" : "card", made);
      });
      const tall = Math.max(...cards.map(({ box }) => box.height));
      cards.forEach(({ box, skin }, i) => {
        skin.dress(skin.look, CARD, tall);
        skin.input!.hitArea.setTo(0, 0, skin.width, skin.height);
        flow.box.add(box.setPosition(flow.x + i * (CARD + GAP), flow.y));
      });
      flow.y += tall + (row + COLUMNS < found.items.length ? GAP : 0);
    }
  };

  const pages = found ? Math.ceil(found.total / search.size) : 0;
  if (pages < 2) return { head, body };
  const turn = (page: number) => set("page", page as S["page"]);
  const foot = (scene: Phaser.Scene) => {
    const from = Math.max(1, Math.min(search.page - 2, pages - NUMBERS + 1));
    const numbers = Array.from({ length: Math.min(NUMBERS, pages) }, (_, i) => from + i);
    const size = { width: 54, height: 42 };
    return [
      new Button(scene, "", () => turn(search.page - 1), { ...size, icon: "back", off: search.page === 1 }),
      ...numbers.map((page) => new Button(scene, String(page), () => turn(page), { ...size, width: Math.max(54, String(page).length * 15 + 24), on: page === search.page })),
      new Button(scene, "", () => turn(search.page + 1), { ...size, icon: "next", off: search.page === pages }),
    ];
  };
  return { head, body, foot };
}
