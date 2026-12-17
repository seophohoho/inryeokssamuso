import type * as Phaser from "phaser";
import type { ContestDetail, ContestSummary } from "@shared/types/contracts";
import type { ContestSearch } from "../data/server";
import { Button, Link } from "../ui/button";
import { paper } from "../ui/flow";
import { Select, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE } from "../ui/theme";
import { SHEET, SIDE, SPACE, type Board, type Draw } from "./board";
import { browse, SIX } from "./browse";
import { day, openSite, SAMPLE_NOTE, stateRow, tagBox, techNames } from "./parts";
import { anyPost, postForm, postList } from "./posts";

const TITLE = "공모전 게시판 (견본)";
const KIND: Record<string, string> = { CONTEST: "공모전", HACKATHON: "해커톤", EVENT: "행사", OTHER: "기타" };
const KINDS: Option[] = [["", "모든 종류"], ...Object.entries(KIND)];

const anyContest = (): ContestSearch => ({ keyword: "", kind: "", dev_only: true, open_only: false, sort: "latest", page: 1, size: SIX });

type Period = Pick<ContestSummary, "apply_starts_on" | "apply_ends_on">;

function phase({ apply_starts_on: from, apply_ends_on: to }: Period) {
  const today = day(new Date());
  if (to && to < today) return "접수 마감";
  if (from && from > today) return "접수 전";
  return from || to ? "접수 중" : "";
}

const isOver = (contest: Period) => phase(contest) === "접수 마감";
const period = ({ apply_starts_on: from, apply_ends_on: to }: Period) => (from || to ? `${from ?? ""} ~ ${to ?? ""}`.trim() : "-");
const kindOf = ({ kind }: Pick<ContestSummary, "kind">) => (kind ? KIND[kind] : "");

const recruit = (scene: Phaser.Scene, board: Board, { id, source_title }: ContestSummary | ContestDetail, look: "wood" | "red", width: number) =>
  new Button(scene, "이 공모전으로 모집글 쓰기", () => void board.go(postForm(null, { id, source_title })), { look, width, size: SIZE.small });

export const contestList: Draw = async (board) => {
  const search = board.remember("contests", anyContest);
  const parts = await browse<ContestSearch, ContestSummary>(board, {
    search,
    fresh: anyContest,
    hint: "제목이나 요약으로 찾기",
    filters: (scene, set) => [
      new Select(scene, board.shell.place, KINDS, search.kind, (value) => set("kind", value)),
      new Toggle(scene, "개발 관련만", search.dev_only, (value) => set("dev_only", value)),
      new Toggle(scene, "접수 중만", search.open_only, (value) => set("open_only", value)),
    ],
    sorts: [["latest", "최신순"], ["deadline", "마감 빠른 순"]],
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
        flow.put(recruit(scene, board, contest, "wood", flow.width), 12);
      },
    }),
  });
  return { title: TITLE, calm: SAMPLE_NOTE, ...parts };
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
      calm: SAMPLE_NOTE,
      body: (flow) => {
        const { scene, y } = flow;
        const sheet = paper(scene, old ? "card_old" : "card", SHEET, 36, (inner) => {
          inner.text(contest.source_title, { size: SIZE.title, bold: true });
          stateRow(inner, kindOf(contest), phase(contest), old, 12);
          inner.text(contest.summary ?? contest.source_description ?? "설명이 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("주최", contest.organizer ?? "-");
          inner.pair("접수", period(contest));
          inner.pair("참가 조건", contest.eligibility ?? "-");
          if (contest.technologies.length) inner.pair("기술", tagBox(scene, inner.width - 144, techNames(contest.technologies)));
          inner.pair("원문", new Link(scene, "새 창에서 보기", () => openSite(contest.source_url)));
        });
        const side = paper(scene, "card", SIDE, 24, (inner) => {
          inner.text("팀 모으기", { size: SIZE.body, bold: true });
          inner.text(total ? `이 공모전으로 모집 중인 팀이 ${total}곳 있습니다.` : "아직 이 공모전으로 모집하는 팀이 없습니다.", { size: SIZE.small }, 9);
          if (total) inner.put(new Button(scene, "모집글 보기", () => void board.go(postList({ ...anyPost(), contest: ref })), { width: inner.width }), 18);
          inner.put(recruit(scene, board, contest, "red", inner.width), 12);
        });
        flow.put(sheet.box);
        flow.box.add(side.box.setPosition(flow.x + SHEET + SPACE, y));
        flow.y = Math.max(flow.y, y + side.box.height);
      },
    };
  };
