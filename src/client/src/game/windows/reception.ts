import * as Phaser from "phaser";
import { ApiRequestError } from "@/shared/api/request";
import { describeError } from "@/shared/api/errors";
import type { StudentSummary } from "@shared/types/contracts";
import { keepConversation, keptConversation } from "../activity";
import { createConversation, loadMessages, sendMessage } from "../data/agent";
import { contactWords } from "../data/contact";
import { contactStudent } from "../data/server";
import { Roster, wantsPeople } from "../scout/roster";
import type { ScoutScene } from "../scout/show";
import { HEIGHT, PX, WIDTH } from "../size";
import { babble } from "../sounds";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { group, paper, text, type Flow } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { BARK, ceil3, CREAM, INK, SHADE, SIZE, SOFT } from "../ui/theme";
import { MAIN, PAD, WIDE, type App, type WindowScene } from "../ui/window";

const TITLE = "안내원";
const CALM = "공모전, 팀원, 교육생을 물어보세요.";
const ROW = 57;
const SPACE = 9;
const CHIP = 54;
const BETWEEN = 12;
const INSIDE = 18;
const MINE = 660;
const THEIRS = 780;
const FACE = { x: 64, y: 11, h: 44 };
const LONGEST = 300;
const HEADLINE = 100;
const TYPE = 28;
const NEAR = 12;
const SLOP = 14;

const WAITING = "답을 만드는 중입니다.";
const EMPTY = "답을 만들지 못했습니다.";
const CUT = "답을 끝까지 만들지 못했습니다.";
const FAILED = "안내원을 잠시 사용할 수 없습니다. 잠시 후 다시 시도해 주세요.";
const HURRY = "화면을 누르면 답이 한 번에 나옵니다.";
const ALERT = { title: "서류를 꺼내지 못했습니다", wide: 660, ms: 2600 };

const SUGGESTIONS = [
  { icon: "search", words: "마감이 가까운 공모전 알려줘" },
  { icon: "team", words: "Django 할 줄 아는 백엔드 팀원 찾아줘" },
  { icon: "pin", words: "대전 16기 AI 하는 교육생 보여줘", paint: BARK },
];

const TOOLS = [
  ["contest", "공모전"],
  ["teammate", "팀원"],
  ["student", "교육생"],
];

const searching = (tool: string) => `${TOOLS.find(([key]) => tool.includes(key))?.[1] ?? "자료"} 찾는 중입니다.`;

type Mail = "sending" | "sent";

interface Line {
  mine: boolean;
  words: string;
  said?: string;
  status?: string;
  note?: string;
  cards?: StudentSummary[];
}

interface Typing {
  line: Line;
  timer: Phaser.Time.TimerEvent;
  words: string;
  whole: string;
  label: Phaser.GameObjects.Text | null;
  at: number | null;
  isHurried: boolean;
}

export class Reception implements App {
  private shell!: WindowScene;
  private field!: Field;
  private send!: Button;
  private fresh!: Button;
  private lines: Line[] = [];
  private conversation: string | null = null;
  private pending: AbortController | null = null;
  private typing: Typing | null = null;
  private tall = 0;
  private mails = new Map<string, Mail>();

  open(shell: WindowScene) {
    this.shell = shell;
    shell.show({ title: TITLE, calm: CALM, fixed: (box) => this.desk(box), body: (flow) => this.draw(flow) });
    shell.input.on("pointerup", (pointer: Phaser.Input.Pointer) => {
      if (this.typing && pointer.getDistance() <= SLOP) this.typing.isHurried = true;
    });
    void this.restore();
  }

  private async restore() {
    const abort = new AbortController();
    this.hold(abort);
    try {
      const id = keptConversation();
      if (!id) return this.hold(null);
      const rows = await loadMessages(id, abort.signal);
      const lines: Line[] = [];
      let shown: StudentSummary[] = [];
      for (const row of rows) {
        if (row.role === "USER") lines.push({ mine: true, words: row.content });
        else if (row.role === "TOOL") {
          const payload = row.tool_payload as { cards?: StudentSummary[] } | null;
          if (payload?.cards?.length) shown.push(...payload.cards);
        } else {
          const line: Line = { mine: false, words: row.content };
          if (shown.length) line.cards = shown;
          shown = [];
          lines.push(line);
        }
      }
      if (abort.signal.aborted) return;
      this.conversation = id;
      this.lines = lines;
    } catch {
      if (abort.signal.aborted) return;
    }
    this.hold(null);
  }

  shut() {
    this.pending?.abort();
    this.typing?.timer.remove();
    this.typing = null;
  }

  private desk(box: Phaser.GameObjects.Container) {
    const { shell } = this;
    const left = MAIN.x + PAD;
    const top = MAIN.y + MAIN.h - ROW;
    const size = { width: ROW, height: ROW };
    this.fresh = new Button(shell, "", () => this.restart(), { ...size, icon: "plus", paint: INK }).setPosition(left, top);
    this.field = new Field(shell, {
      width: WIDE - (ROW + SPACE) * 2,
      hint: "질문을 입력해 주세요",
      max: LONGEST,
      onEnter: (words) => void this.ask(words),
    }).setPosition(left + ROW + SPACE, top);
    this.send = new Button(shell, "", () => void this.ask(this.field.value), { ...size, icon: "next", look: "main", paint: CREAM }).setPosition(left + WIDE - ROW, top);
    box.add([this.fresh, this.field, this.send]);
    this.tall = top - BETWEEN - MAIN.y;
    return { ...MAIN, h: this.tall };
  }

  private draw(flow: Flow) {
    const column = flow.column(PAD, WIDE, 6);
    if (this.lines.length) this.lines.forEach((line, i) => this.bubble(column, line, i ? BETWEEN : 0));
    else this.welcome(column);
    flow.y = column.y;
  }

  private welcome(flow: Flow) {
    const { scene } = flow;
    const hello = group(scene, flow.width, (inner) => {
      const face = new Phaser.GameObjects.Image(scene, 0, -FACE.y * PX, "hall", "receptionist").setOrigin(0).setScale(PX);
      inner.middle(new Phaser.GameObjects.Container(scene, 0, 0, [face]).setSize(FACE.x * PX, FACE.h * PX));
      inner.text("안녕하세요, 안내원입니다.", { size: SIZE.title, bold: true, align: "center" }, BETWEEN);
      inner.text("무엇을 도와드릴까요?", { size: SIZE.small, color: SOFT, align: "center" }, 6);
    });
    const low = this.tall - SUGGESTIONS.length * (CHIP + BETWEEN) - 6;
    flow.put(hello, Math.max(0, (low - hello.height) / 2));
    flow.y = Math.max(flow.y + BETWEEN, low);
    SUGGESTIONS.forEach(({ icon, words, paint }, i) => flow.middle(new Button(scene, words, () => void this.ask(words), { icon, paint }), i ? BETWEEN : 0));
  }

  private bubble(flow: Flow, line: Line, gap: number) {
    const { scene } = flow;
    const { mine, said, status, note, cards } = line;
    const words = said ?? line.words;
    if (mine) {
      const label = text(scene, words, { width: MINE - INSIDE * 2 });
      const { box } = paper(scene, "card_old", ceil3(label.width + INSIDE * 2), INSIDE, (inner) => inner.put(label));
      flow.right(box, gap);
      return;
    }
    const { box } = paper(scene, "card", THEIRS, INSIDE, (inner) => {
      const label = words ? inner.text(words) : null;
      if (this.typing?.line === line) this.typing.label = label;
      cards?.forEach((card) => this.card(inner, card, words ? SPACE * 2 : 0));
      if (status) inner.text(status, { size: SIZE.small, color: SOFT }, words ? SPACE : 0);
      if (note && said === undefined) inner.text(note, { size: SIZE.small, color: SOFT }, SPACE);
    });
    flow.put(box, gap);
  }

  private card(inner: Flow, student: StudentSummary, gap: number) {
    const { scene } = inner;
    const mail = this.mails.get(student.user_id);
    const busy = student.participation_status !== "SEEKING";
    const roles = student.desired_roles.join(", ") || "-";
    const skills = student.technologies.map((tech) => tech.name).join(", ") || "-";
    const sheet = paper(scene, busy ? "card_old" : "card", inner.width, INSIDE, (card) => {
      card.text(student.nickname, { bold: true });
      card.text(`희망 직무  ${roles}`, { size: SIZE.small, color: SOFT }, 6);
      card.text(`기술  ${skills}`, { size: SIZE.small, color: SOFT }, 3);
      const label = mail === "sending" ? "보내는 중입니다" : mail === "sent" ? "보냈습니다" : "MatterMost 보내기";
      card.put(new Button(scene, label, () => void this.mail(student.user_id), { look: "main", off: busy || mail !== undefined }), 12);
    });
    inner.put(sheet.box, gap);
  }

  private async mail(id: string) {
    this.mails.set(id, "sending");
    this.refresh();
    let words = "";
    try {
      words = contactWords(await contactStudent(id));
      this.mails.set(id, "sent");
    } catch (error) {
      if (error instanceof ApiRequestError && error.body.code === "ALREADY_CONTACTED") this.mails.set(id, "sent");
      else {
        this.mails.delete(id);
        words = describeError(error).message;
      }
    }
    if (words) this.shell.say(words);
    this.refresh();
    return words;
  }

  private get scout() {
    return this.shell.scene.get("scout") as ScoutScene;
  }

  private stage() {
    const roster = new Roster();
    this.scout.show(this.shell, { cast: roster.cast, desk: { mailOf: (id) => this.mails.get(id), mail: (id) => this.mail(id) } });
    return roster;
  }

  private alert(words: string) {
    this.scout.fail();
    openPopup(this.shell, (popup) => {
      const shade = new Phaser.GameObjects.Rectangle(popup, 0, 0, WIDTH, HEIGHT, SHADE, 0.5).setOrigin(0);
      const { box } = paper(popup, "panel", ALERT.wide, 42, (flow) => {
        flow.text(ALERT.title, { size: SIZE.title, bold: true, align: "center" });
        flow.text(words, { align: "center" }, 18);
      });
      popup.frame.add([shade, box.setPosition((WIDTH - box.width) / 2, Math.round((HEIGHT - box.height) / 2))]);
      popup.time.delayedCall(ALERT.ms, () => popup.close());
    });
  }

  private type(line: Line) {
    if (this.typing) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      line.status = undefined;
      return this.shell.redraw();
    }
    line.said = "";
    const timer = this.shell.time.addEvent({ delay: TYPE, loop: true, callback: () => this.step() });
    this.typing = { line, timer, words: "", whole: "", label: null, at: null, isHurried: false };
  }

  private step() {
    const { typing, shell } = this;
    if (!typing || this.scout.isOpen || shell.input.activePointer.isDown) return;
    const { line, isHurried } = typing;
    if (typing.words !== line.words) {
      const ruler = text(shell, line.words, { width: THEIRS - INSIDE * 2 });
      typing.words = line.words;
      typing.whole = ruler.getWrappedText().join("\n");
      ruler.destroy();
    }
    const { whole } = typing;
    const before = line.said ?? "";
    if (before.length >= whole.length) {
      if (!this.pending) this.finish();
      return;
    }
    if (!before && !isHurried) shell.say(HURRY);
    let letters = isHurried ? whole.length : before.length + 1;
    while (letters < whole.length && !whole[letters - 1].trim()) letters += 1;
    line.said = whole.slice(0, letters);
    line.status = undefined;
    if (!before || line.said.split("\n").length !== before.split("\n").length) this.refresh();
    else typing.label?.setText(line.said);
    if (!isHurried) babble(shell, letters);
  }

  private finish() {
    const { typing } = this;
    if (!typing) return;
    typing.timer.remove();
    typing.line.said = typing.line.status = undefined;
    this.refresh();
    this.typing = null;
  }

  private refresh() {
    const { shell, typing } = this;
    if (!typing) return shell.redraw();
    const kept = shell.at;
    const isFollowing = typing.at === null || Math.abs(typing.at - kept) <= NEAR;
    shell.redraw();
    if (!typing.label) return;
    let top = typing.label.parentContainer;
    while (top.parentContainer) top = top.parentContainer;
    top.emit("reveal", typing.label);
    typing.at = shell.at;
    if (!isFollowing) shell.at = kept;
  }

  private restart() {
    this.finish();
    this.lines = [];
    this.conversation = null;
    this.field.setValue("");
    this.shell.redraw();
  }

  private hold(pending: AbortController | null) {
    this.pending = pending;
    this.fresh.setOff(pending !== null);
    this.send.setOff(pending !== null);
    this.refresh();
  }

  private async ask(question: string) {
    const content = question.trim();
    if (!content || this.pending) return;
    this.finish();
    if (this.conversation && this.conversation !== keptConversation()) {
      this.conversation = null;
      this.lines = [];
    }
    const abort = new AbortController();
    const reply: Line = { mine: false, words: "", status: WAITING };
    this.lines.push({ mine: true, words: content }, reply);
    if (this.field.value.trim() === content) this.field.setValue("");
    this.hold(abort);
    const wanted = wantsPeople(content);
    let roster = null as Roster | null;
    let broken = false;
    const judge = () => {
      if (roster && !roster.settled) roster.close();
    };
    try {
      this.conversation ??= await createConversation(Array.from(content).slice(0, HEADLINE).join(""), abort.signal);
      keepConversation(this.conversation);
      await sendMessage(
        this.conversation,
        content,
        {
          text: (words) => {
            judge();
            reply.words += words;
            this.type(reply);
          },
          tool: (name) => {
            reply.status = searching(name);
            this.shell.redraw();
          },
          found: (students) => {
            reply.cards = [...(reply.cards ?? []), ...students];
            this.shell.redraw();
          },
          roster: (students) => {
            if (!wanted || abort.signal.aborted) return;
            roster ??= this.stage();
            roster.add(students);
          },
        },
        abort.signal,
      );
      judge();
    } catch {
      broken = true;
    }
    if (abort.signal.aborted) return;
    if (broken) reply.note = reply.words ? CUT : FAILED;
    else if (!reply.words) reply.note = EMPTY;
    if (broken && roster && !roster.settled) {
      roster.close();
      this.alert(FAILED);
    }
    if (!this.typing) reply.status = undefined;
    this.hold(null);
  }
}
