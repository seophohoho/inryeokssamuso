import type * as Phaser from "phaser";
import affiliations from "@shared/config/affiliations.json";
import type { ContactResult, ContestSummary, GithubLink, GithubSummary, GithubSyncStatus, Profile, Project, Technology } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { Button, Link } from "../ui/button";
import { Field, type FieldLook } from "../ui/field";
import { contactWords } from "../data/contact";
import { CONSENT } from "../onboarding/script";
import { group, paper, text, type Flow, type Node } from "../ui/flow";
import { Tag, TAG_TALL } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { Portrait } from "../ui/portrait";
import { ACCENT, INK, SIZE, SOFT, WINE } from "../ui/theme";
import type { Board } from "./board";
import { grass } from "./grass";

export const day = (stamp: string | Date) => new Date(stamp).toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" });

export const isOver = ({ apply_ends_on: to }: Pick<ContestSummary, "apply_ends_on">) => to !== null && to < day(new Date());

export const tagBox = (scene: Phaser.Scene, width: number, names: string[], size: number = SIZE.body) =>
  group(scene, width, (flow) => {
    if (names.length) {
      flow.row(names.map((name) => new Tag(scene, name, undefined, width - 24)), { space: 9, line: 9 });
    } else {
      const none = text(scene, "-", { size });
      flow.box.add(none.setPosition(flow.x, Math.round((TAG_TALL - none.height) / 2)));
      flow.y = TAG_TALL;
    }
  });

export function stateRow(flow: Flow, words: string, more: string | null, old: boolean, gap = 6) {
  const { scene } = flow;
  flow.row([...(words ? [text(scene, words, { size: SIZE.small, bold: true, color: old ? INK : ACCENT })] : []), ...(more ? [text(scene, more, { size: SIZE.small })] : [])], { gap, space: 15 });
}

export const techNames = (technologies: Technology[]) => technologies.map(({ name }) => name);

export const techOptions = (technologies: Technology[]) => technologies.map(({ id, name, aliases }): Option => [id, name, aliases]);

export const nameOf = (technologies: Technology[], id: string) => technologies.find((one) => one.id === id)?.name ?? "";

export function openSite(url: string) {
  if (/^https?:\/\//i.test(url)) window.open(url, "_blank", "noopener,noreferrer");
}

export const CAMPUSES = affiliations.campuses.map(({ campus_code, name }): Option => [campus_code, name]);
export const COHORTS = affiliations.cohorts.map((cohort): Option => [String(cohort), `${cohort}기`]);
export const CLASSES = affiliations.classes.map((class_no): Option => [String(class_no), `${class_no}반`]);

export function placeOf({ campus, cohort, class_no }: Pick<Profile, "campus" | "cohort" | "class_no">) {
  const name = affiliations.campuses.find(({ campus_code }) => campus_code === campus)?.name;
  return [name, cohort && `${cohort}기`, class_no && `${class_no}반`].filter(Boolean).join(" ") || "-";
}

export function warn(flow: Flow, wrong?: string[]) {
  if (wrong) flow.text(wrong[0], { size: SIZE.small, bold: true, color: WINE }, 6);
}

export function entry(flow: Flow, title: string, look: Omit<FieldLook, "width">, wrong?: string[]) {
  flow.text(title, { bold: true }, 24);
  flow.put(new Field(flow.scene, { ...look, width: flow.width }), 6).setWrong(Boolean(wrong));
  warn(flow, wrong);
}

export interface Letter {
  words: string;
  send: () => Promise<ContactResult>;
  off: boolean;
  state: "fresh" | "sending" | "sent";
}

export function letterButton(scene: Phaser.Scene, board: Board, letter: Letter) {
  const { words, send, off, state } = letter;
  const post = () => {
    letter.state = "sending";
    board.redraw();
    const work = async () => {
      try {
        const result = await send();
        letter.state = "sent";
        return result;
      } catch (error) {
        const repeated = error instanceof ApiRequestError && error.body.code === "ALREADY_CONTACTED";
        letter.state = repeated ? "sent" : "fresh";
        throw error;
      }
    };
    void board.act(work, contactWords, async () => board.redraw());
  };
  return new Button(scene, { fresh: words, sending: "보내는 중입니다", sent: "보냈습니다" }[state], post, { look: "main", off: off || state !== "fresh" });
}

const REPOSITORIES_SHOWN = 5;
const TOPICS_SHOWN = 4;
const SYNC_WORDS: Record<GithubSyncStatus, string> = { PENDING: "수집 대기 중", COLLECTING: "수집 중", SUCCEEDED: "수집 완료", FAILED: "수집 실패" };

const MARK = 57;
const FACE = 120;
const BESIDE = 24;
const CONSENT_SPACE = 30;

export function consentCard(scene: Phaser.Scene, width: number) {
  return paper(scene, "card", width, 24, (inner) => {
    const half = (inner.width - CONSENT_SPACE) / 2;
    const ends = CONSENT.columns.map((sections, i) => {
      const column = inner.column(i * (half + CONSENT_SPACE), half);
      sections.forEach(({ heading, items }, j) => {
        column.text(heading, { size: SIZE.small, bold: true }, j ? 9 : 0);
        for (const item of items) column.text(`· ${item}`, { size: SIZE.small, spacing: 3 });
      });
      return column.y;
    });
    inner.y = Math.max(...ends);
    inner.text(CONSENT.refusal, { size: SIZE.small, color: SOFT }, 9);
  }).box;
}

export function nameplate(flow: Flow, nickname: string, photo: string | null, login: string | null) {
  const { scene } = flow;
  const top = flow.y;
  const visit = () => {
    if (login) openSite(`https://github.com/${login}`);
  };
  const mark = new Button(scene, "", visit, { icon: "github", width: MARK, height: MARK, off: !login });
  const title = text(scene, nickname, { size: SIZE.title, bold: true, width: flow.width - FACE - BESIDE - MARK - 18 });
  flow.lead(new Portrait(scene, nickname, photo, FACE), title, BESIDE);
  const tall = flow.y - top;
  mark.setPosition(flow.x + flow.width - MARK, top + Math.round((tall - MARK) / 2));
  flow.box.add(mark);
}

export const isCollecting = (link: GithubLink | null) => link?.sync_status === "PENDING" || link?.sync_status === "COLLECTING";

export type Shelf = { open: boolean };

export function activity(flow: Flow, board: Board, github: GithubSummary, shelf: Shelf, link?: GithubLink | null) {
  const { scene } = flow;
  const { login, last_synced_at: synced, total_contributions: total, contributions, repositories } = github;
  const small = { size: SIZE.small, color: SOFT };
  flow.text("GitHub", { size: SIZE.body, bold: true }, 42);
  flow.put(new Link(scene, login, () => openSite(`https://github.com/${login}`)), 15);
  if (link) {
    flow.text([SYNC_WORDS[link.sync_status], link.last_synced_at && day(link.last_synced_at)].filter(Boolean).join(" · "), small, 3);
    if (link.error_message) flow.text(link.error_message, { size: SIZE.small, bold: true, color: WINE }, 3);
  }
  if (!synced) {
    if (!link) flow.text("아직 수집 전입니다.", small, 3);
    return;
  }
  flow.text(`최근 1년 기여 ${total}회 · 저장소 ${repositories.length}개`, small, 3);
  flow.put(grass(scene, flow.width, contributions), 12);
  flow.y += 9;
  for (const { name, description, primary_language: language, topics, html_url: url } of shelf.open ? repositories : repositories.slice(0, REPOSITORIES_SHOWN)) {
    flow.put(new Link(scene, name, () => openSite(url), { width: flow.width }), 15);
    const tags = [language, ...topics.slice(0, TOPICS_SHOWN)].filter(Boolean).join(" · ");
    if (tags) flow.text(tags, small, 3);
    if (description) flow.text(description, {}, 3);
  }
  const more = repositories.length - REPOSITORIES_SHOWN;
  if (more <= 0) return;
  const flip = () => {
    shelf.open = !shelf.open;
    board.redraw();
  };
  flow.put(new Button(scene, shelf.open ? "접기" : `${more}개 더 보기`, flip, { size: SIZE.small, height: 45 }), 18);
}

export function works(flow: Flow, projects: Project[], tools?: (project: Project) => Node[]) {
  if (!projects.length) return;
  flow.text("프로젝트 경험", { size: SIZE.body, bold: true }, 42);
  for (const project of projects) {
    const { title, role, description, url, started_on: from, ended_on: to } = project;
    flow.text(title, { bold: true }, 15);
    const when = [role, from && `${from} ~ ${to ?? ""}`.trim()].filter(Boolean).join(" · ");
    if (when) flow.text(when, { size: SIZE.small, color: SOFT }, 3);
    if (description) flow.text(description, {}, 3);
    if (url) flow.put(new Link(flow.scene, "저장소 보기", () => openSite(url)), 6);
    if (tools) flow.row(tools(project), { gap: 12, space: 9 });
  }
}
