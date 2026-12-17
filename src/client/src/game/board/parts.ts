import type * as Phaser from "phaser";
import type { PostSummary, Project, Technology } from "@shared/types/contracts";
import { Link } from "../ui/button";
import { group, icon, text, type Flow, type Node } from "../ui/flow";
import { Seats, Tag } from "../ui/inputs";
import { ACCENT, INK, SIZE, SOFT } from "../ui/theme";

export const day = (stamp: string | Date) => new Date(stamp).toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" });

export const tagBox = (scene: Phaser.Scene, width: number, names: string[]) => group(scene, width, (flow) => flow.row(names.map((name) => new Tag(scene, name, undefined, width - 24)), { space: 9, line: 9 }));

export function stateRow(flow: Flow, words: string, more: string | Node | null, old: boolean, gap = 6) {
  const { scene } = flow;
  const rest = typeof more === "string" ? text(scene, more, { size: SIZE.small }) : more;
  flow.row([...(words ? [text(scene, words, { size: SIZE.small, bold: true, color: old ? INK : ACCENT })] : []), ...(rest ? [rest] : [])], { gap, space: 15 });
}

export const seatsOf = (scene: Phaser.Scene, { accepted_count, headcount }: Pick<PostSummary, "accepted_count" | "headcount">) => new Seats(scene, accepted_count, headcount);

export const techNames = (technologies: Technology[]) => technologies.map(({ name }) => name);

export const nameOf = (technologies: Technology[], id: string) => technologies.find((one) => one.id === id)?.name ?? "";

export const sorted = (words: string[]) => [...new Set(words)].sort((a, b) => a.localeCompare(b, "ko"));

export function openSite(url: string) {
  if (/^https?:\/\//i.test(url)) window.open(url, "_blank", "noopener,noreferrer");
}

export function sealed(flow: Flow, title: string, words: string) {
  flow.middle(icon(flow.scene, "seal"), 0);
  flow.put(text(flow.scene, title, { size: SIZE.body, bold: true, width: flow.width, align: "center" }), 12);
  flow.put(text(flow.scene, words, { size: SIZE.small, width: flow.width, align: "center" }), 6);
}

export function works(flow: Flow, projects: Project[]) {
  if (!projects.length) return;
  flow.text("프로젝트 경험", { size: SIZE.body, bold: true }, 42);
  for (const { title, role, description, url, started_on: from, ended_on: to } of projects) {
    flow.text(title, { bold: true }, 15);
    const when = [role, from && `${from} ~ ${to ?? ""}`.trim()].filter(Boolean).join(" · ");
    if (when) flow.text(when, { size: SIZE.small, color: SOFT }, 3);
    flow.text(description, {}, 3);
    if (url) flow.put(new Link(flow.scene, "저장소 보기", () => openSite(url)), 6);
  }
}
