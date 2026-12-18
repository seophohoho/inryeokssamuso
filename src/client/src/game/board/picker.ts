import { Button } from "../ui/button";
import { Field } from "../ui/field";
import type { Flow } from "../ui/flow";
import { Select, Tag } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, SOFT } from "../ui/theme";
import type { Board, Shell } from "./board";

const WORD = 30;

interface Look {
  title: string;
  known: Option[];
  picked: string[];
  change: (picked: string[]) => void;
  free?: boolean;
  most?: number;
}

export const allChoices = (board: Board) => board.once("choices", board.guild.choices);

export const optionsOf = (names: string[]) => names.map((name): Option => [name, name]);

export class Picker {
  private typed = "";
  private field: Field | null = null;
  private picked: string[];

  constructor(private readonly look: Look) {
    this.picked = look.picked;
  }

  settle() {
    if (this.typed.trim()) this.add(this.typed);
  }

  draw(flow: Flow, shell: Shell) {
    const { title, known, free = false, most = Infinity } = this.look;
    const { scene, width } = flow;
    flow.text(title, { bold: true }, 24);
    this.field = null;
    if (this.picked.length >= most) {
      flow.text(`${most}개까지 넣을 수 있습니다.`, { size: SIZE.small, color: SOFT }, 6);
    } else {
      const rest = known.filter(([key]) => !this.picked.includes(key));
      const menu = new Select(scene, shell.place, rest, "", (key) => this.add(key), { title: free ? "고르기" : "기술 고르기", width: free ? 150 : width });
      if (free) {
        const enter = (words: string) => {
          this.add(words);
          this.field?.open();
        };
        const button = new Button(scene, "추가", () => this.settle());
        this.field = new Field(scene, {
          width: width - menu.width - button.width - 12,
          hint: "목록에 없으면 직접 적기",
          max: WORD,
          value: this.typed,
          onChange: (words) => (this.typed = words),
          onEnter: enter,
        });
        flow.row([menu, this.field, button], { gap: 6, space: 6 });
      } else {
        flow.put(menu, 6);
      }
    }
    flow.row(this.picked.map((key) => new Tag(scene, known.find(([one]) => one === key)?.[1] ?? key, () => this.set(this.picked.filter((other) => other !== key)))), { gap: 12, space: 9, line: 9 });
  }

  private add(words: string) {
    const word = words.trim();
    const key = this.look.known.find(([one, label]) => one === word || label.toLowerCase() === word.toLowerCase())?.[0] ?? word;
    this.typed = "";
    this.set(key && !this.picked.includes(key) ? [...this.picked, key] : this.picked);
  }

  private set(picked: string[]) {
    this.picked = picked;
    this.look.change(picked);
  }
}
