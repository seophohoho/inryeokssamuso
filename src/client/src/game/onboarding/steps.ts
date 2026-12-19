import * as Phaser from "phaser";
import choices from "@shared/config/choices.json";
import profileSchema from "@shared/schemas/profile.json";
import type { OnboardingInput, Technology } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { CAMPUSES, CLASSES, COHORTS, warn } from "../board/parts";
import type { Look } from "../character/look";
import { fetchTechnologies } from "../data/server";
import { Button } from "../ui/button";
import { Field } from "../ui/field";
import { paper, text, type Flow, type Node } from "../ui/flow";
import { Select, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { Skin } from "../ui/skin";
import { BLUE, TRACK, SIZE, SOFT, ceil3 } from "../ui/theme";
import { MIDDLE_BODY, WIDE, type App, type Page, type WindowScene } from "../ui/window";
import type { World } from "../world/world";
import { AvatarForm } from "./avatar";
import { CONSENT, FIELD_STEPS, GITHUB_CODES, LINES, type Step } from "./script";
import { CLOUD, groupTechnologies, visibleCloudItems } from "./technologies";

const LABEL = 162;
const SPACE = 30;
const LINE = 57;
const BETWEEN = 24;
const CHOICE = 330;
const LOGIN = 480;
const LOGIN_LABEL = 195;
const ROWS = 3;
const MOST = 10;
const QUESTIONS: Step[] = ["github", "affiliation", "interest", "tech"];

function questionBadge(scene: Phaser.Scene, current: number) {
  const label = text(scene, `질문 ${current} / ${QUESTIONS.length}`, { bold: true });
  const height = 60;
  const start = ceil3(label.width) + 42;
  const width = start + QUESTIONS.length * 27 + 15;
  const badge = new Phaser.GameObjects.Container(scene).setSize(width, height);
  badge.add(new Skin(scene, "panel", width, height));
  badge.add(label.setOrigin(0, 0.5).setPosition(21, height / 2));
  QUESTIONS.forEach((_, index) => {
    const color = index < current ? BLUE : TRACK;
    badge.add(new Phaser.GameObjects.Rectangle(scene, start + index * 27, 21, 21, 18, color).setOrigin(0));
  });
  return badge;
}

const githubPattern = new RegExp(profileSchema.$defs.onboarding_input.properties.github_login.pattern);

export interface Stage {
  say: (words: string) => void;
  saved: () => void;
  leave: () => void;
}

export class Onboarding implements App {
  readonly locked = true;
  private shell!: WindowScene;
  private avatar?: AvatarForm;
  private step: Step = "github";
  private login = "";
  private consent = false;
  private campus = "";
  private cohort = "";
  private classNo = "";
  private roles: string[] = [];
  private domains: string[] = [];
  private cloudExpanded = false;
  private picked: string[] = [];
  private technologies: Technology[] | "loading" | "failed" = "loading";
  private wrong: { login?: string[]; consent?: string[] } = {};

  constructor(
    private readonly world: World,
    private readonly stage: Stage,
    private readonly start: Step,
  ) {}

  open(shell: WindowScene) {
    this.shell = shell;
    void this.loadTechnologies();
    this.go(this.start);
  }

  shut() {
    this.avatar?.shut();
  }

  private go(step: Step) {
    this.shut();
    this.step = step;
    this.stage.say(LINES[step]);
    if (step !== "avatar") return this.draw();
    this.avatar ??= new AvatarForm(this.world, {
      back: () => this.go("tech"),
      create: (look, nickname) => this.create(look, nickname),
      done: this.stage.leave,
      say: this.stage.say,
      failed: (error) => this.reject(error),
    });
    this.avatar.open(this.shell);
  }

  private draw(at = 0) {
    this.shell.show(this.page(), at);
  }

  private page(): Page {
    const current = QUESTIONS.indexOf(this.step) + 1;
    const shared = { calm: "", centered: true, corner: (scene: Phaser.Scene) => questionBadge(scene, current) };
    if (this.step === "github") return { ...shared, title: "GitHub", foot: (scene) => this.foot(scene, () => this.skipGithub(), () => this.leaveGithub()), body: (flow) => this.drawGithub(flow) };
    if (this.step === "affiliation") return { ...shared, title: "소속", back: () => this.go("github"), foot: (scene) => this.foot(scene, () => this.skipAffiliation(), () => this.go("interest")), body: (flow) => this.drawAffiliation(flow) };
    if (this.step === "interest") return { ...shared, title: "희망 직무와 관심 분야", back: () => this.go("affiliation"), foot: (scene) => this.foot(scene, () => this.skipInterest(), () => this.go("tech")), body: (flow) => this.drawInterest(flow) };
    return { ...shared, title: "기술", back: () => this.go("interest"), foot: (scene) => this.foot(scene, () => this.skipTech(), () => this.go("avatar")), body: (flow) => this.drawTech(flow) };
  }

  private foot(scene: Phaser.Scene, skip: () => void, next: () => void): Node[] {
    return [new Button(scene, "건너뛰기", skip), new Button(scene, "다음", next, { look: "main" })];
  }

  private drawGithub(flow: Flow) {
    const { scene } = flow;
    const field = new Field(scene, {
      width: 480,
      hint: "예: octocat",
      max: 39,
      value: this.login,
      onChange: (words) => (this.login = words),
      onEnter: () => this.leaveGithub(),
    });
    const row = flow.column((flow.width - LOGIN_LABEL - LOGIN) / 2, LOGIN_LABEL + LOGIN);
    row.pair("GitHub 아이디", field, { label: LOGIN_LABEL, gap: 0, line: LINE });
    warn(row, this.wrong.login);
    flow.y = row.y;
    flow.text("아바타를 생성할 때 GitHub에 실제로 있는 아이디인지 확인합니다.", { size: SIZE.small, color: SOFT, align: "center" }, 6);
    const card = paper(scene, "card", WIDE, 24, (inner) => {
      const half = (inner.width - SPACE) / 2;
      const ends = CONSENT.columns.map((sections, i) => {
        const column = inner.column(i * (half + SPACE), half);
        sections.forEach(({ heading, items }, j) => {
          column.text(heading, { size: SIZE.small, bold: true }, j ? 9 : 0);
          for (const item of items) column.text(`· ${item}`, { size: SIZE.small, spacing: 3 });
        });
        return column.y;
      });
      inner.y = Math.max(...ends);
      inner.text(CONSENT.refusal, { size: SIZE.small, color: SOFT }, 9);
    });
    flow.put(card.box, 12);
    const agree = (consent: boolean) => {
      this.consent = consent;
      this.wrong.consent = undefined;
      this.draw(this.shell.at);
    };
    flow.middle(new Toggle(scene, CONSENT.label, this.consent, agree), 6);
    warn(flow, this.wrong.consent);
  }

  private leaveGithub() {
    const login = this.login.trim();
    this.wrong = {};
    if (login && !githubPattern.test(login)) this.wrong.login = ["GitHub 아이디 형식이 올바르지 않습니다."];
    else if (login && !this.consent) this.wrong.consent = ["GitHub 아이디를 저장하려면 수집에 동의해 주세요."];
    else return this.go("affiliation");
    this.shell.say((this.wrong.login ?? this.wrong.consent)![0]);
    this.draw(this.shell.at);
  }

  private skipGithub() {
    this.login = "";
    this.consent = false;
    this.wrong = {};
    this.go("affiliation");
  }

  private drawAffiliation(flow: Flow) {
    const { scene } = flow;
    const wide = LABEL + CHOICE;
    const block = ROWS * (LINE + BETWEEN);
    const column = flow.column((flow.width - wide) / 2, wide, Math.round((MIDDLE_BODY - block - BETWEEN) / 2) - flow.y);
    const ask = (name: string, options: Option[], value: string, keep: (value: string) => void) => {
      const pick = (chosen: string) => {
        keep(chosen);
        this.draw(this.shell.at);
      };
      column.pair(name, new Select(scene, this.shell.place, [["", "선택 안 함"], ...options], value, pick, { width: CHOICE }), { label: LABEL, gap: BETWEEN, line: LINE });
    };
    ask("캠퍼스", CAMPUSES, this.campus, (value) => (this.campus = value));
    ask("기수", COHORTS, this.cohort, (value) => (this.cohort = value));
    ask("반", CLASSES, this.classNo, (value) => (this.classNo = value));
    flow.y = column.y;
  }

  private skipAffiliation() {
    this.campus = this.cohort = this.classNo = "";
    this.go("interest");
  }

  private drawInterest(flow: Flow) {
    this.drawWishes(flow, "희망 직무", choices.roles, this.roles, 0);
    this.drawWishes(flow, "관심 분야", choices.interest_domains, this.domains, BETWEEN);
  }

  private drawWishes(flow: Flow, title: string, names: string[], picked: string[], gap: number) {
    flow.text(`${title} (${MOST}개까지)`, { bold: true, align: "center" }, gap);
    const chips = names.map((name) => {
      const chip: Button = new Button(
        flow.scene,
        name,
        () => {
          const at = picked.indexOf(name);
          if (at >= 0) picked.splice(at, 1);
          else if (picked.length < MOST) picked.push(name);
          else return this.shell.say(`${MOST}개까지 고를 수 있어요.`);
          chip.setOn(at < 0);
        },
        { size: SIZE.small, height: 45, on: picked.includes(name) },
      );
      return chip;
    });
    flow.row(chips, { gap: 12, space: 9, line: 9, align: "center" });
  }

  private skipInterest() {
    this.roles = [];
    this.domains = [];
    this.go("tech");
  }

  private drawTech(flow: Flow) {
    const { scene } = flow;
    const { technologies } = this;
    if (technologies === "loading") return void flow.text("기술 목록을 불러오는 중입니다.", { align: "center" });
    if (technologies === "failed") {
      flow.text("기술 목록을 불러오지 못했습니다. 건너뛰어도 됩니다.", { align: "center" });
      flow.middle(new Button(scene, "다시 시도", () => void this.loadTechnologies()), 18);
      return;
    }
    if (!technologies.length) return void flow.text("아직 등록된 기술이 없습니다.", { align: "center" });
    for (const [title, items] of groupTechnologies(technologies)) {
      flow.text(title, { bold: true }, BETWEEN);
      const cloud = title === CLOUD ? visibleCloudItems(items, this.picked, this.cloudExpanded) : null;
      const chips = (cloud?.visible ?? items).map(({ id, name }) => {
        const chip: Button = new Button(
          scene,
          `#${name}`,
          () => {
            this.picked = this.picked.includes(id) ? this.picked.filter((other) => other !== id) : [...this.picked, id];
            chip.setOn(this.picked.includes(id));
          },
          { size: SIZE.small, height: 45, on: this.picked.includes(id) },
        );
        return chip;
      });
      if (cloud && cloud.primaryCount < items.length) {
        const label = this.cloudExpanded ? "접기" : "더보기";
        const toggle = new Button(scene, label, () => {
          this.cloudExpanded = !this.cloudExpanded;
          this.draw(this.shell.at);
        }, { size: SIZE.small, height: 45 });
        chips.splice(cloud.primaryCount, 0, toggle);
      }
      flow.row(chips, { gap: 12, space: 9, line: 9 });
    }
  }

  private skipTech() {
    this.picked = [];
    this.go("avatar");
  }

  private async loadTechnologies() {
    this.technologies = "loading";
    if (this.step === "tech") this.draw();
    try {
      this.technologies = await fetchTechnologies();
    } catch {
      this.technologies = "failed";
    }
    if (this.shell.sys.isActive() && this.step === "tech") this.draw();
  }

  private body() {
    const body: OnboardingInput = {};
    const login = this.login.trim();
    if (login) {
      body.github_login = login;
      body.github_consent = true;
    }
    if (this.campus) body.campus = this.campus as OnboardingInput["campus"];
    if (this.cohort) body.cohort = Number(this.cohort) as OnboardingInput["cohort"];
    if (this.classNo) body.class_no = Number(this.classNo) as OnboardingInput["class_no"];
    if (this.roles.length) body.desired_roles = [...this.roles];
    if (this.domains.length) body.interest_domains = [...this.domains];
    if (this.picked.length) body.technology_ids = [...this.picked];
    return body;
  }

  private async create(look: Look, nickname?: string) {
    await this.world.finishOnboarding(this.body(), look, nickname);
    this.stage.saved();
  }

  private reject(error: unknown) {
    const { message, fields } = describeError(error);
    const code = error instanceof ApiRequestError ? error.body.code : "";
    const field = Object.keys(fields).find((name) => name.replace("answers.", "") in FIELD_STEPS);
    const step = GITHUB_CODES.includes(code) ? "github" : field ? FIELD_STEPS[field.replace("answers.", "")] : null;
    const words = field ? fields[field][0] : message;
    if (!step) return this.stage.say(words);
    this.go(step);
    this.shell.say(words);
  }
}
