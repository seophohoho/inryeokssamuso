import type * as Phaser from "phaser";
import type { PostDetail, PostStatus, PostSummary, Technology, UserRef } from "@shared/types/contracts";
import type { ContestRef, PostDraft, PostSearch } from "../data/server";
import { Button, Link } from "../ui/button";
import { paper, text } from "../ui/flow";
import { Select } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, SOFT } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Board, Draw, Wrong } from "./board";
import { browse, SIX, type Card } from "./browse";
import { day, entry, letterButton, nameOf, stateRow, tagBox, techNames, type Letter } from "./parts";
import { optionsOf, Picker } from "./picker";
import { studentDetail } from "./students";

const TITLE = "팀원 모집";
const STATUS: Record<PostStatus, string> = { OPEN: "모집 중", CLOSED: "마감" };
const NO_LIMIT = 99;
const MOST_ROLES = 10;

export const anyPost = (): PostSearch => ({ keyword: "", role: "", status: "OPEN", technology_ids: [], contest: null, sort: "latest", page: 1, size: SIX });

const callName = (board: Board, user: UserRef) => (board.guild.isMe(user) ? `${user.nickname} (나)` : user.nickname);

const person = (scene: Phaser.Scene, board: Board, user: UserRef) =>
  board.guild.isMe(user) ? text(scene, callName(board, user), { bold: true }) : new Link(scene, user.nickname, () => void board.go(studentDetail(user.user_id)));

export const allChoices = (board: Board) => board.once("choices", board.guild.choices);

const postCard =
  (board: Board) =>
  (scene: Phaser.Scene, post: PostSummary): Card => ({
    title: post.title,
    old: post.status === "CLOSED",
    open: () => void board.go(postDetail(post.id)),
    fill: (flow) => {
      stateRow(flow, STATUS[post.status], null, post.status === "CLOSED");
      if (post.roles.length) flow.text(post.roles.join(", "), { size: SIZE.small }, 6);
      if (post.technologies.length) flow.put(tagBox(scene, flow.width, techNames(post.technologies)), 12);
      const when = text(scene, day(post.created_at), { size: SIZE.small, color: SOFT });
      flow.text(callName(board, post.author), { size: SIZE.small, color: SOFT }, 15);
      flow.box.add(when.setPosition(flow.x + flow.width - when.width, flow.y - when.height));
    },
  });

export const postList: Draw = async (board) => {
  const search = board.remember("posts", anyPost);
  const { roles, technologies } = await allChoices(board);
  const parts = await browse<PostSearch, PostSummary>(board, {
    search,
    tools: {
      fresh: anyPost,
      hint: "제목이나 설명으로 찾기",
      filters: (scene, set, sort) => [
        new Select(scene, board.shell.place, [["", "모든 직무"], ...optionsOf(roles)], search.role, (value) => set("role", value)),
        new Select(scene, board.shell.place, Object.entries(STATUS), search.status, (value) => set("status", value as PostStatus), { width: 150 }),
        techSelect(scene, board, technologies, search.technology_ids, (ids) => set("technology_ids", ids)),
        sort,
      ],
      chips: (set) => search.technology_ids.map((id) => ({ name: nameOf(technologies, id), erase: () => set("technology_ids", search.technology_ids.filter((other) => other !== id)) })),
      sorts: [["latest", "최신순"], ["relevance", "관련도순"]],
      action: { label: "모집글 쓰기", done: () => void board.go(postForm(null)) },
    },
    load: (wanted) => board.guild.findPosts(wanted),
    none: "조건에 맞는 모집글이 없습니다.",
    card: postCard(board),
  });
  return { title: TITLE, calm: "", ...parts };
};

export const contestPosts = (contest: ContestRef): Draw => {
  const search = { ...anyPost(), contest };
  return async (board) => {
    const parts = await browse<PostSearch, PostSummary>(board, {
      search,
      load: (wanted) => board.guild.findPosts(wanted),
      none: "이 공모전으로 모집하는 글이 없습니다.",
      card: postCard(board),
    });
    return { title: TITLE, calm: "", ...parts };
  };
};

export function techSelect(scene: Phaser.Scene, board: Board, technologies: Technology[], ids: string[], done: (ids: string[]) => void, width = 180) {
  const rest = technologies.filter(({ id }) => !ids.includes(id)).map(({ id, name }): Option => [id, name]);
  return new Select(scene, board.shell.place, rest, "", (id) => done([...ids, id]), { title: "기술 추가", width });
}

export const postDetail =
  (id: string): Draw =>
  async (board) => {
    const post = await board.guild.post(id);
    const mine = board.guild.isMe(post.author);
    const old = post.status === "CLOSED";
    const state = { armed: false };
    const letter: Letter = { words: "작성자에게 MatterMost 보내기", send: () => board.guild.contactAuthor(id), off: old, state: "fresh" };
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, old ? "card_old" : "card", WIDE, 36, (inner) => {
          inner.text(post.title, { size: SIZE.title, bold: true });
          stateRow(inner, STATUS[post.status], null, old, 12);
          inner.text(post.description || "설명이 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("작성자", person(scene, board, post.author));
          inner.pair("올린 날", day(post.created_at));
          if (post.roles.length) inner.pair("직무", post.roles.join(", "));
          if (post.technologies.length) inner.pair("기술", tagBox(scene, inner.width - 144, techNames(post.technologies)));
          if (post.contest) inner.pair("공모전", post.contest.source_title);
          inner.row(mine ? controls(scene, board, post, state) : [letterButton(scene, board, letter)], { gap: 36, align: "center" });
        });
        flow.put(sheet.box);
      },
    };
  };

function controls(scene: Phaser.Scene, board: Board, post: PostDetail, state: { armed: boolean }) {
  const closing = post.status === "OPEN";
  const remove = () => {
    if (state.armed) return void board.act(() => board.guild.removePost(post.id), "모집글을 떼어 냈습니다.", () => board.back());
    state.armed = true;
    board.redraw();
  };
  return [
    new Button(scene, "수정", () => void board.go(postForm(post))),
    new Button(scene, closing ? "마감" : "다시 모집", () => void board.act(() => board.guild.setPostStatus(post.id, closing ? "CLOSED" : "OPEN"), closing ? "모집을 마감했습니다." : "다시 모집합니다.")),
    new Button(scene, state.armed ? "한 번 더 누르면 삭제" : "삭제", remove, { look: state.armed ? "red" : "wood" }),
  ];
}

export const postForm =
  (post: PostDetail | null, contest: ContestRef | null = null): Draw =>
  async (board) => {
    const fixed = post?.contest ?? contest;
    const draft: PostDraft = {
      title: post?.title ?? "",
      description: post?.description ?? "",
      headcount: post?.headcount ?? NO_LIMIT,
      roles: post?.roles ?? [],
      technology_ids: post?.technologies.map(({ id }) => id) ?? [],
      contest: fixed,
    };
    let wrong: Wrong = {};

    const change = <K extends keyof PostDraft>(key: K, value: PostDraft[K]) => {
      draft[key] = value;
      board.dirty = true;
    };
    const pick = (roles: string[]) => {
      change("roles", roles);
      board.redraw();
    };
    const roles = fixed ? null : new Picker({ title: "직무", known: optionsOf((await allChoices(board)).roles), picked: draft.roles, change: pick, free: true, most: MOST_ROLES });
    const submit = () => {
      roles?.settle();
      let id = post?.id ?? "";
      const work = async () => {
        if (post) await board.guild.updatePost(id, draft);
        else id = await board.guild.createPost(draft);
      };
      const next = () => (post ? board.back() : board.replace(postDetail(id)));
      void board.act(work, post ? "모집글을 고쳤습니다." : "모집글을 게시판에 붙였습니다.", next, (fields) => (wrong = fields));
    };

    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, "card", WIDE, 36, (inner) => {
          inner.text(post ? "모집글 수정" : "모집글 쓰기", { size: SIZE.title, bold: true });
          entry(inner, "제목", { hint: "예: 교육 데이터 서비스 프론트 구합니다", max: 100, value: draft.title, onChange: (words) => change("title", words) }, wrong.title);
          entry(inner, "설명", { height: roles ? 120 : 165, area: true, hint: "무엇을 만드는지, 어떤 사람을 찾는지 적어 주세요.", value: draft.description, onChange: (words) => change("description", words) }, wrong.description);
          roles?.draw(inner, board.shell);
          inner.row([new Button(scene, post ? "고치기" : "게시판에 붙이기", submit, { look: "main" }), new Button(scene, "취소", () => void board.back())], { gap: 36, align: "center" });
        });
        flow.middle(sheet.box);
      },
    };
  };
