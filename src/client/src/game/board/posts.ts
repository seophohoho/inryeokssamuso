import type * as Phaser from "phaser";
import type { PostDetail, PostKind, PostStatus, PostSummary, UserRef } from "@shared/types/contracts";
import type { ContestRef, PostDraft, PostSearch } from "../data/server";
import { Button, Link } from "../ui/button";
import { Field } from "../ui/field";
import { clip, group, paper, text } from "../ui/flow";
import { Select, TAG_TALL, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, WINE } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Board, Draw, Wrong } from "./board";
import { browse, SIX, type Card } from "./browse";
import { day, entry, isOver, letterButton, openSite, stateRow, tagBox, warn, type Letter } from "./parts";
import { allChoices, optionsOf, Picker } from "./picker";
import { studentDetail } from "./students";

const TITLE = "팀원 모집 게시판";
const STATUS: Record<PostStatus, string> = { OPEN: "모집 중", CLOSED: "마감" };
const KIND: Record<PostKind, string> = { CONTEST: "공모전", HACKATHON: "해커톤", PROJECT: "프로젝트", OTHER: "기타" };
const KINDS = Object.keys(KIND) as PostKind[];
const MOST_CONTESTS = 100;
const MOST_ROLES = 10;
const MOST_ADDRESS = 500;
const TYPED = "직접 입력";
const TYPED_NOTE = "작성자가 직접 적은 주소입니다. 서비스가 확인한 주소가 아닙니다.";
const ROLES = "모집 직무";
const NAME = 105;
const CONTEST_OVER = "공모전 접수가 마감되어 글을 수정하거나 다시 모집할 수 없습니다.";

export const anyPost = (): PostSearch => ({ keyword: "", role: "", status: "OPEN", contest: null, sort: "latest", page: 1, size: SIX });

const callName = (board: Board, user: UserRef) => (board.guild.isMe(user) ? `${user.nickname} (나)` : user.nickname);

const person = (scene: Phaser.Scene, board: Board, user: UserRef) =>
  board.guild.isMe(user) ? text(scene, callName(board, user), { bold: true }) : new Link(scene, user.nickname, () => void board.go(studentDetail(user.user_id)));

const hasContest = (kind: PostKind | null) => kind === "CONTEST" || kind === "HACKATHON";

const contestOver = ({ contest }: PostDetail) => contest !== null && isOver(contest);

const site = (scene: Phaser.Scene, title: string, url: string | null, width: number, size: number = SIZE.body) =>
  url ? new Link(scene, title, () => openSite(url), { width, size }) : clip(text(scene, title, { size }), width);

const bare = (url: string) => url.replace(/^https?:\/\//i, "");

const typedSite = (scene: Phaser.Scene, url: string, width: number) =>
  group(scene, width, (flow) => {
    const mark = text(scene, TYPED, { size: SIZE.small, color: WINE });
    flow.row([mark, new Link(scene, bare(url), () => openSite(url), { width: width - mark.width - 9, size: SIZE.small })], { space: 9 });
  });

const typedSiteNote = (scene: Phaser.Scene, url: string, width: number) =>
  group(scene, width, (flow) => {
    flow.put(new Link(scene, bare(url), () => openSite(url), { width }));
    flow.text(TYPED_NOTE, { size: SIZE.small, color: WINE }, 3);
  });

const pickable = (board: Board) =>
  board.once("pickable", async () => {
    const { items } = await board.guild.findContests({ keyword: "", kind: "", dev_only: true, open_only: false, sort: "latest", page: 1, size: MOST_CONTESTS });
    return items.filter((contest) => !isOver(contest)).map(({ id, source_title }): Option => [id, source_title]);
  });

const postCard =
  (board: Board) =>
  (scene: Phaser.Scene, post: PostSummary): Card => ({
    title: post.title,
    old: post.status === "CLOSED",
    open: () => void board.go(postDetail(post.id)),
    fill: (flow) => {
      const look = { label: NAME, size: SIZE.small };
      const wide = flow.width - NAME;
      stateRow(flow, STATUS[post.status], day(post.created_at), post.status === "CLOSED");
      flow.pair("종류", post.kind ? KIND[post.kind] : "-", { ...look, gap: 9 });
      const contest = post.contest_title ? site(scene, post.contest_title, post.contest_url, wide, SIZE.small) : post.external_url ? typedSite(scene, post.external_url, wide) : "-";
      flow.pair("대회", contest, { ...look, gap: 3 });
      flow.pair(ROLES, tagBox(scene, wide, post.roles, SIZE.small), { ...look, gap: 6, line: TAG_TALL });
      flow.pair("작성자", callName(board, post.author), { ...look, gap: 6 });
    },
  });

export const postList: Draw = async (board) => {
  const search = board.remember("posts", anyPost);
  const { roles } = await allChoices(board);
  const parts = await browse<PostSearch, PostSummary>(board, {
    search,
    tools: {
      fresh: anyPost,
      hint: "제목이나 설명으로 찾기",
      filters: (scene, set, sort) => [
        new Select(scene, board.shell.place, [["", "모든 직무"], ...optionsOf(roles)], search.role, (value) => set("role", value)),
        new Select(scene, board.shell.place, Object.entries(STATUS), search.status, (value) => set("status", value as PostStatus)),
        sort(),
      ],
      sorts: [["latest", "최신순"], ["oldest", "오래된순"]],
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
          inner.pair("종류", KIND[post.kind]);
          const wide = inner.width - 144;
          inner.pair("대회", post.contest ? site(scene, post.contest.source_title, post.contest.source_url, wide) : post.external_url ? typedSiteNote(scene, post.external_url, wide) : "-");
          inner.pair(ROLES, post.roles.length ? tagBox(scene, wide, post.roles) : "-");
          if (mine && contestOver(post)) inner.text(CONTEST_OVER, { size: SIZE.small, color: WINE }, 30);
          inner.row(mine ? controls(scene, board, post, state) : [letterButton(scene, board, letter)], { gap: 36, align: "center" });
        });
        flow.put(sheet.box);
      },
    };
  };

function controls(scene: Phaser.Scene, board: Board, post: PostDetail, state: { armed: boolean }) {
  const closing = post.status === "OPEN";
  const over = contestOver(post);
  const remove = () => {
    if (state.armed) return void board.act(() => board.guild.removePost(post.id), "모집글을 떼어 냈습니다.", () => board.back());
    state.armed = true;
    board.redraw();
  };
  return [
    new Button(scene, "수정", () => void board.go(postForm(post)), { off: over }),
    new Button(scene, closing ? "마감" : "다시 모집", () => void board.act(() => board.guild.setPostStatus(post.id, closing ? "CLOSED" : "OPEN"), closing ? "모집을 마감했습니다." : "다시 모집합니다."), { off: over && !closing }),
    new Button(scene, state.armed ? "한 번 더 누르면 삭제" : "삭제", remove, { look: state.armed ? "red" : "wood" }),
  ];
}

export const postForm =
  (post: PostDetail | null, contest: ContestRef | null = null): Draw =>
  async (board) => {
    const locked = Boolean(contest);
    const draft: PostDraft = {
      kind: post?.kind ?? (contest ? "CONTEST" : null),
      title: post?.title ?? "",
      description: post?.description ?? "",
      roles: post?.roles ?? [],
      technology_ids: post?.technologies.map(({ id }) => id) ?? [],
      contest: post?.contest ?? contest,
      external_url: post?.external_url ?? "",
    };
    let typed = Boolean(draft.external_url);
    const [choices, listed] = await Promise.all([allChoices(board), locked ? [] : pickable(board)]);
    const contests = draft.contest && !listed.some(([id]) => id === draft.contest?.id) ? [[draft.contest.id, draft.contest.source_title] as const, ...listed] : listed;
    let wrong: Wrong = {};

    const change = <K extends keyof PostDraft>(key: K, value: PostDraft[K]) => {
      draft[key] = value;
      board.dirty = true;
    };
    const pick = (roles: string[]) => {
      change("roles", roles);
      board.redraw();
    };
    const clear = (direct: boolean) => {
      typed = direct;
      draft.contest = null;
      draft.external_url = "";
      delete wrong.contest_id;
      delete wrong.external_url;
    };
    const choose = (kind: PostKind) => {
      if (locked || kind === draft.kind) return;
      change("kind", kind);
      if (!hasContest(kind)) clear(false);
      delete wrong.kind;
      board.redraw();
    };
    const flip = (direct: boolean) => {
      clear(direct);
      board.dirty = true;
      board.redraw();
    };
    const link = (id: string) => {
      change("contest", { id, source_title: contests.find(([key]) => key === id)?.[1] ?? "" });
      delete wrong.contest_id;
      board.redraw();
    };
    const roles = new Picker({ title: ROLES, known: optionsOf(choices.roles), picked: draft.roles, change: pick, free: true, most: MOST_ROLES });
    const submit = () => {
      roles.settle();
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
          entry(inner, "설명", { height: 120, area: true, hint: "무엇을 만드는지, 어떤 사람을 찾는지 적어 주세요.", value: draft.description, onChange: (words) => change("description", words) }, wrong.description);
          inner.text("종류", { bold: true }, 24);
          inner.row(KINDS.map((kind) => new Button(scene, KIND[kind], () => choose(kind), { on: kind === draft.kind, off: locked && kind !== draft.kind })), { gap: 6, space: 9 });
          warn(inner, wrong.kind);
          if (hasContest(draft.kind)) {
            inner.text("대회", { bold: true }, 24);
            if (locked) inner.text(draft.contest?.source_title ?? "", {}, 6);
            else if (typed) inner.put(new Field(scene, { width: inner.width, hint: "https://로 시작하는 대회 주소", max: MOST_ADDRESS, value: draft.external_url, onChange: (words) => change("external_url", words) }), 6).setWrong(Boolean(wrong.external_url ?? wrong.contest_id));
            else inner.put(new Select(scene, board.shell.place, contests, draft.contest?.id ?? "", link, { width: inner.width, ...(draft.contest ? {} : { title: "대회 고르기" }) }), 6);
            warn(inner, (typed ? wrong.external_url : undefined) ?? wrong.contest_id);
            if (!locked) inner.put(new Toggle(scene, "목록에 없으면 주소 직접 적기", typed, flip));
          }
          roles.draw(inner, board.shell);
          inner.row([new Button(scene, post ? "고치기" : "게시판에 붙이기", submit, { look: "main" }), new Button(scene, "취소", () => void board.back())], { gap: 36, align: "center" });
        });
        flow.middle(sheet.box);
      },
    };
  };
