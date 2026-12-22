import type * as Phaser from "phaser";
import type { ContestDetail, ContestSummary } from "@shared/types/contracts";
import type { ContestSearch } from "../data/server";
import { Button, Link, type ButtonLook } from "../ui/button";
import { icon, paper, text } from "../ui/flow";
import { Select, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE } from "../ui/theme";
import { WIDE } from "../ui/window";
import { SPACE, type Board, type Draw } from "./board";
import { browse, SIX } from "./browse";
import { day, isOver, openSite, stateRow } from "./parts";
import { anyPost, contestPosts, postForm } from "./posts";

const TITLE = "공모전 게시판";
const KIND: Record<string, string> = { CONTEST: "공모전", HACKATHON: "해커톤", EVENT: "행사", OTHER: "기타" };
const KINDS: Option[] = [["", "모든 종류"], ...Object.entries(KIND)];

const anyContest = (): ContestSearch => ({ keyword: "", kind: "", dev_only: true, open_only: false, sort: "latest", page: 1, size: SIX });

type Period = Pick<ContestSummary, "apply_starts_on" | "apply_ends_on">;

function phase(contest: Period) {
  const { apply_starts_on: from, apply_ends_on: to } = contest;
  if (isOver(contest)) return "접수 마감";
  if (from && from > day(new Date())) return "접수 전";
  return from || to ? "접수 중" : "";
}

const period = ({ apply_starts_on: from, apply_ends_on: to }: Period) => (from || to ? `${from ?? ""} ~ ${to ?? ""}`.trim() : "-");
const kindOf = ({ kind }: Pick<ContestSummary, "kind">) => (kind ? KIND[kind] : "");

const recruit = (scene: Phaser.Scene, board: Board, contest: ContestSummary | ContestDetail, look: ButtonLook) => {
  const { id, source_title } = contest;
  return new Button(scene, "이 공모전으로 모집글 쓰기", () => void board.go(postForm(null, { id, source_title })), { ...look, off: isOver(contest) });
};

export const contestList: Draw = async (board) => {
  const search = board.remember("contests", anyContest);
  const parts = await browse<ContestSearch, ContestSummary>(board, {
    search,
    tools: {
      fresh: anyContest,
      hint: "제목이나 요약으로 찾기",
      filters: (scene, set, sort) => [
        new Select(scene, board.shell.place, KINDS, search.kind, (value) => set("kind", value)),
        sort(),
        new Toggle(scene, "접수 중만", search.open_only, (value) => set("open_only", value)),
      ],
      sorts: [["latest", "최신순"], ["deadline", "마감 빠른 순"]],
    },
    load: (wanted) => board.guild.findContests(wanted),
    none: "조건에 맞는 공모전이 없습니다.",
    card: (scene, contest) => ({
      title: contest.source_title,
      old: isOver(contest),
      open: () => void board.go(contestDetail(contest.id)),
      fill: (flow) => {
        stateRow(flow, kindOf(contest), phase(contest), isOver(contest));
        if (contest.summary) flow.text(contest.summary, { size: SIZE.small, lines: 2 }, 6);
        flow.pair("주최", contest.organizer ?? "-", { label: 60, size: SIZE.small, gap: 9 });
        flow.pair("접수", period(contest), { label: 60, size: SIZE.small, gap: 3 });
        flow.put(recruit(scene, board, contest, { width: flow.width, size: SIZE.small }), 12);
      },
    }),
  });
  return { title: TITLE, calm: "", ...parts };
};

const contestDetail =
  (id: string): Draw =>
  async (board) => {
    const contest = await board.guild.contest(id);
    const ref = { id, source_title: contest.source_title };
    const { total } = await board.guild.findPosts({ ...anyPost(), contest: ref });
    const old = isOver(contest);
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const call = paper(scene, "callout", WIDE, 24, (inner) => {
          const words = total ? `이 공모전으로 모집 중인 팀이 ${total}곳 있습니다.` : "아직 이 공모전으로 모집하는 팀이 없습니다.";
          inner.row([icon(scene, "team"), text(scene, words, { bold: true })]);
          if (total) inner.right(new Button(scene, "모집글 보기", () => void board.go(contestPosts(ref))), 12);
        });
        const sheet = paper(scene, old ? "card_old" : "card", WIDE, 36, (inner) => {
          inner.text(contest.source_title, { size: SIZE.title, bold: true });
          stateRow(inner, kindOf(contest), phase(contest), old, 12);
          inner.text(contest.summary ?? contest.source_description ?? "설명이 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("주최", contest.organizer ?? "-");
          inner.pair("접수", period(contest));
          inner.pair("참가 조건", contest.eligibility.length ? contest.eligibility.join(", ") : "-");
          const more: [string, string | null][] = [
            ["분야", contest.field_raw ?? (contest.field.length ? contest.field.join(", ") : null)],
            ["지역", contest.region_raw ?? contest.region],
            ["활동 기간", contest.activity_period],
            ["혜택·상금", contest.prize],
          ];
          for (const [label, value] of more) if (value) inner.pair(label, value);
          inner.pair("원문", new Link(scene, "새 창에서 보기", () => openSite(contest.source_url)));
          inner.middle(recruit(scene, board, contest, { look: "main" }), 36);
        });
        flow.put(call.box);
        flow.put(sheet.box, SPACE);
      },
    };
  };
