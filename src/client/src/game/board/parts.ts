import type * as Phaser from "phaser";
import affiliations from "@shared/config/affiliations.json";
import type { Profile, Project, Technology } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { Button, Link } from "../ui/button";
import { Field, type FieldLook } from "../ui/field";
import { group, text, type Flow, type Node } from "../ui/flow";
import { Tag, TAG_TALL } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { ACCENT, INK, SIZE, SOFT, WINE } from "../ui/theme";
import type { Board } from "./board";

export const day = (stamp: string | Date) => new Date(stamp).toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" });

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
  send: () => Promise<unknown>;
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
        await send();
        letter.state = "sent";
      } catch (error) {
        const repeated = error instanceof ApiRequestError && error.body.code === "ALREADY_CONTACTED";
        letter.state = repeated ? "sent" : "fresh";
        throw error;
      }
    };
    void board.act(work, "Mattermost로 보냈습니다. 답장을 기다려 주세요.", async () => board.redraw());
  };
  return new Button(scene, { fresh: words, sending: "보내는 중입니다", sent: "보냈습니다" }[state], post, { look: "main", off: off || state !== "fresh" });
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
