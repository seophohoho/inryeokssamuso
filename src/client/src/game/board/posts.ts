import type * as Phaser from "phaser";
import type { JoinProposal, JoinRequest, MatchStatus, MyMatch, PostDetail, PostStatus, PostSummary, Technology, UserRef } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import type { ContestRef, PostDraft, PostSearch } from "../data/server";
import { Button, Link } from "../ui/button";
import { Field } from "../ui/field";
import { paper, text, type Flow } from "../ui/flow";
import { Select, Stepper, Tag } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, SOFT, WINE } from "../ui/theme";
import { WIDE } from "../ui/window";
import { SHEET, SIDE, SPACE, type Board, type Draw } from "./board";
import { browse, SIX, type Card } from "./browse";
import { day, nameOf, sealed, seatsOf, sorted, stateRow, tagBox, techNames } from "./parts";
import { studentDetail } from "./students";

const TITLE = "팀원 모집";
const STATUS: Record<PostStatus, string> = { OPEN: "모집 중", CLOSED: "마감" };
const ANSWER: Record<MatchStatus, string> = { PENDING: "대기 중", ACCEPTED: "수락함", REJECTED: "거절함", CANCELED: "취소함" };

export const anyPost = (): PostSearch => ({ keyword: "", role: "", status: "OPEN", technology_ids: [], contest: null, sort: "latest", page: 1, size: SIX });

const callName = (board: Board, user: UserRef) => (board.guild.isMe(user) ? `${user.nickname} (나)` : user.nickname);

const person = (scene: Phaser.Scene, board: Board, user: UserRef, width?: number) =>
  board.guild.isMe(user) ? text(scene, callName(board, user), { bold: true }) : new Link(scene, user.nickname, () => void board.go(studentDetail(user.user_id)), { width });

export const loadChoices = (board: Board) => Promise.all([board.once("choices", board.guild.choices), board.once("technologies", board.guild.technologies)]);

const postCard =
  (board: Board) =>
  (scene: Phaser.Scene, post: PostSummary): Card => ({
    title: post.title,
    old: post.status === "CLOSED",
    open: () => void board.go(postDetail(post.id)),
    fill: (flow) => {
      stateRow(flow, STATUS[post.status], seatsOf(scene, post), post.status === "CLOSED");
      if (post.roles.length) flow.text(post.roles.join(", "), { size: SIZE.small }, 6);
      if (post.technologies.length) flow.put(tagBox(scene, flow.width, techNames(post.technologies)), 12);
      const when = text(scene, day(post.created_at), { size: SIZE.small, color: SOFT });
      flow.text(callName(board, post.author), { size: SIZE.small, color: SOFT }, 15);
      flow.box.add(when.setPosition(flow.x + flow.width - when.width, flow.y - when.height));
    },
  });

export const postList: Draw = async (board) => {
  const search = board.remember("posts", anyPost);
  const [{ post_roles }, technologies] = await loadChoices(board);
  const roles = sorted(post_roles);
  const parts = await browse<PostSearch, PostSummary>(board, {
    search,
    tools: {
      fresh: anyPost,
      hint: "제목이나 설명으로 찾기",
      filters: (scene, set, sort) => [
        new Select(scene, board.shell.place, [["", "모든 직무"], ...roles.map((role): Option => [role, role])], search.role, (value) => set("role", value)),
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
    const [requests, proposals] = mine ? await Promise.all([board.guild.requestsOf(id), board.guild.proposalsOf(id)]) : [[], []];
    const state = { armed: false, message: "" };
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene, y } = flow;
        const old = post.status === "CLOSED";
        const sheet = paper(scene, old ? "card_old" : "card", SHEET, 36, (inner) => {
          inner.text(post.title, { size: SIZE.title, bold: true });
          stateRow(inner, STATUS[post.status], seatsOf(scene, post), old, 12);
          inner.text(post.description || "설명이 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("작성자", person(scene, board, post.author));
          inner.pair("올린 날", day(post.created_at));
          if (post.roles.length) inner.pair("직무", post.roles.join(", "));
          if (post.technologies.length) inner.pair("기술", tagBox(scene, inner.width - 144, techNames(post.technologies)));
          if (post.contest) inner.pair("공모전", post.contest.source_title);
          if (mine) inner.row(controls(scene, board, post, state), { gap: 36 });
        });
        flow.put(sheet.box);
        const side = flow.column(SHEET + SPACE, SIDE);
        side.y = y;
        if (mine) {
          side.put(received(scene, board, post, requests));
          side.put(invited(scene, board, proposals), SPACE);
        } else {
          side.put(joining(scene, board, post, state));
        }
        flow.y = Math.max(flow.y, side.y);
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

const blockedBy = ({ status, accepted_count, headcount }: PostDetail) =>
  status === "CLOSED" ? "마감한 글이라 수락할 수 없습니다." : accepted_count >= headcount ? "자리가 차서 더 수락할 수 없습니다." : "";

function offered(scene: Phaser.Scene, board: Board, post: PostDetail, { id, status }: MyMatch) {
  const author = post.author.nickname;
  const blocked = blockedBy(post);
  const answer = (next: "ACCEPTED" | "REJECTED") =>
    void board.act(() => board.guild.answerProposal(id, next), next === "ACCEPTED" ? "제안을 수락했습니다." : "제안을 거절했습니다.");
  return paper(scene, "card", SIDE, 24, (flow) => {
    if (status === "ACCEPTED") return sealed(flow, "함께하게 되었습니다", `${author}님의 제안을 수락했습니다.`);
    flow.text("합류 제안", { size: SIZE.body, bold: true });
    flow.text(`${author}님이 함께하자고 제안했습니다.`, { size: SIZE.small }, 9);
    if (blocked) flow.text(blocked, { size: SIZE.small }, 9);
    flow.row([new Button(scene, "수락", () => answer("ACCEPTED"), { off: blocked !== "" }), new Button(scene, "거절", () => answer("REJECTED"))], { gap: 12 });
  }).box;
}

function joining(scene: Phaser.Scene, board: Board, post: PostDetail, state: { message: string }) {
  const offer = post.my_join_proposal;
  if (offer?.status === "PENDING" || offer?.status === "ACCEPTED") return offered(scene, board, post, offer);
  const sent = post.my_join_request;
  const author = post.author.nickname;
  if (sent) {
    const [title, words] = {
      PENDING: ["요청을 보냈습니다", `${author}님의 답을 기다리는 중입니다.`],
      ACCEPTED: ["함께하게 되었습니다", `${author}님이 요청을 수락했습니다.`],
      REJECTED: ["이번에는 함께하지 못합니다", `${author}님이 요청을 거절했습니다.`],
      CANCELED: ["요청을 취소했습니다", ""],
    }[sent.status];
    return paper(scene, "card", SIDE, 24, (flow) => {
      sealed(flow, title, words);
      if (sent.status === "PENDING") flow.middle(new Button(scene, "요청 취소", () => void board.act(() => board.guild.cancelRequest(sent.id), "요청을 취소했습니다.")), 21);
    }).box;
  }
  if (post.status === "CLOSED") {
    return paper(scene, "card_old", SIDE, 24, (flow) => {
      flow.text("마감된 모집글입니다", { size: SIZE.body, bold: true });
      flow.text("새 요청을 보낼 수 없습니다.", { size: SIZE.small }, 9);
    }).box;
  }
  return paper(scene, "card", SIDE, 24, (flow) => {
    flow.text("참여 요청", { size: SIZE.body, bold: true });
    if (post.accepted_count >= post.headcount) flow.text("지금은 자리가 찼지만 요청은 보낼 수 있습니다.", { size: SIZE.small }, 9);
    message(flow, board, state, "해 본 일과 맡고 싶은 일을 적어 보세요.");
    flow.put(new Button(scene, "참여 요청 보내기", () => void board.act(() => board.guild.sendRequest(post.id, state.message), "참여 요청을 보냈습니다."), { look: "main", width: flow.width }), 18);
  }).box;
}

export function message(flow: Flow, board: Board, state: { message: string }, hint: string) {
  flow.text("메시지 (선택)", { size: SIZE.small }, 12);
  flow.put(
    new Field(flow.scene, {
      width: flow.width,
      height: 150,
      area: true,
      hint,
      max: 500,
      value: state.message,
      onChange: (words) => {
        state.message = words;
        board.dirty = words !== "";
      },
    }),
    6,
  );
}

function received(scene: Phaser.Scene, board: Board, post: PostDetail, requests: JoinRequest[]) {
  const blocked = blockedBy(post);
  const answer = ({ id, applicant }: JoinRequest, status: "ACCEPTED" | "REJECTED") =>
    void board.act(() => board.guild.answerRequest(id, status), `${applicant.nickname}님의 요청을 ${status === "ACCEPTED" ? "수락했습니다." : "거절했습니다."}`);
  return paper(scene, "card", SIDE, 24, (flow) => {
    flow.text("받은 요청", { size: SIZE.body, bold: true });
    if (!requests.length) flow.text("아직 받은 요청이 없습니다.", { size: SIZE.small }, 9);
    if (blocked && requests.some(({ status }) => status === "PENDING")) flow.text(blocked, { size: SIZE.small }, 9);
    for (const request of requests) {
      match(flow, board, request.applicant, request);
      if (request.status !== "PENDING") continue;
      flow.row([new Button(scene, "수락", () => answer(request, "ACCEPTED"), { off: blocked !== "" }), new Button(scene, "거절", () => answer(request, "REJECTED"))], { gap: 12 });
    }
  }).box;
}

function invited(scene: Phaser.Scene, board: Board, proposals: JoinProposal[]) {
  return paper(scene, "card", SIDE, 24, (flow) => {
    flow.text("제안한 교육생", { size: SIZE.body, bold: true });
    if (!proposals.length) flow.text("아직 보낸 제안이 없습니다.", { size: SIZE.small }, 9);
    for (const proposal of proposals) {
      match(flow, board, proposal.invitee, proposal);
      if (proposal.status !== "PENDING") continue;
      flow.put(new Button(scene, "제안 취소", () => void board.act(() => board.guild.cancelProposal(proposal.id), "제안을 취소했습니다.")), 12);
    }
  }).box;
}

function match(flow: Flow, board: Board, user: UserRef, { status, message: words }: { status: MatchStatus; message: string | null }) {
  const { scene } = flow;
  const state = text(scene, ANSWER[status], { size: SIZE.small, color: SOFT });
  const name = flow.put(person(scene, board, user, flow.width - state.width - 12), 21);
  flow.box.add(state.setPosition(flow.x + flow.width - state.width, name.y + 2));
  if (words) flow.text(words, { size: SIZE.small }, 3);
}

export const postForm =
  (post: PostDetail | null, contest: ContestRef | null = null): Draw =>
  async (board) => {
    const [[{ post_roles, student_roles }, technologies], { items }] = await Promise.all([
      loadChoices(board),
      board.guild.findContests({ keyword: "", kind: "", dev_only: true, open_only: false, sort: "latest", page: 1, size: 100 }),
    ]);
    const known = sorted([...post_roles, ...student_roles]);
    const contests = items.map(({ id, source_title }): ContestRef => ({ id, source_title }));
    const draft: PostDraft = {
      title: post?.title ?? "",
      description: post?.description ?? "",
      headcount: post?.headcount ?? 2,
      roles: [...(post?.roles ?? [])],
      technology_ids: post?.technologies.map(({ id }) => id) ?? [],
      contest: post?.contest ?? contest,
    };
    const choices: ContestRef[] = draft.contest && !contests.some(({ id }) => id === draft.contest!.id) ? [draft.contest, ...contests] : contests;
    let wrong: Record<string, string[]> = {};
    let role = "";
    let roleField: Field | null = null;

    const change = <K extends keyof PostDraft>(key: K, value: PostDraft[K]) => {
      draft[key] = value;
      board.dirty = true;
    };
    const addRole = (words: string) => {
      const name = known.find((one) => one.toLowerCase() === words.trim().toLowerCase()) ?? words.trim();
      role = "";
      if (name && !draft.roles.includes(name)) change("roles", [...draft.roles, name]);
      board.redraw();
    };
    const submit = async () => {
      if (role.trim()) addRole(role);
      try {
        if (post) {
          await board.guild.updatePost(post.id, draft);
          await board.back();
        } else {
          await board.replace(postDetail(await board.guild.createPost(draft)));
        }
        board.shell.say(post ? "모집글을 고쳤습니다." : "모집글을 게시판에 붙였습니다.");
      } catch (error) {
        if (!(error instanceof ApiRequestError)) throw error;
        wrong = error.body.fields ?? {};
        board.redraw();
        board.shell.say(error.body.message);
      }
    };

    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, "card", WIDE, 36, (inner) => {
          const half = (inner.width - 36) / 2;
          const complain = (to: Flow, key: string) => {
            if (wrong[key]) to.text(wrong[key][0], { size: SIZE.small, bold: true, color: WINE }, 6);
          };
          const pair = (left: (to: Flow) => void, right: (to: Flow) => void) => {
            const a = inner.column(0, half, 24);
            const b = inner.column(half + 36, half, 24);
            left(a);
            right(b);
            inner.y = Math.max(a.y, b.y);
          };
          inner.text(post ? "모집글 수정" : "모집글 쓰기", { size: SIZE.title, bold: true });

          inner.text("제목", { bold: true }, 24);
          const title = inner.put(new Field(scene, { width: inner.width, hint: "예: 교육 데이터 서비스 프론트 구합니다", max: 100, value: draft.title, onChange: (words) => change("title", words) }), 6);
          title.setWrong("title" in wrong);
          complain(inner, "title");

          inner.text("설명", { bold: true }, 24);
          inner.put(new Field(scene, { width: inner.width, height: 150, area: true, hint: "무엇을 만드는지, 어떤 사람을 찾는지 적어 주세요.", value: draft.description, onChange: (words) => change("description", words) }), 6);

          pair(
            (to) => {
              to.text("모집 인원", { bold: true });
              to.put(new Stepper(scene, draft.headcount, { wrong: "headcount" in wrong }, (count) => change("headcount", count)), 6);
              complain(to, "headcount");
            },
            (to) => {
              to.text("공모전", { bold: true });
              const options: Option[] = [["", "선택 안 함"], ...choices.map(({ id, source_title }): Option => [id, source_title])];
              const pick = (id: string) => {
                change("contest", choices.find((one) => one.id === id) ?? null);
                board.redraw();
              };
              to.put(new Select(scene, board.shell.place, options, draft.contest?.id ?? "", pick, { width: half }), 6);
            },
          );
          pair(
            (to) => {
              to.text("직무", { bold: true });
              const rest = known.filter((name) => !draft.roles.includes(name)).map((name): Option => [name, name]);
              roleField = new Field(scene, {
                width: half - 162,
                hint: "적고 Enter",
                max: 30,
                value: role,
                onChange: (words) => (role = words),
                onEnter: (words) => {
                  addRole(words);
                  roleField?.open();
                },
              });
              to.row([roleField, new Select(scene, board.shell.place, rest, "", addRole, { title: "고르기", width: 150 })], { gap: 6 });
              to.row(draft.roles.map((name) => new Tag(scene, name, () => { change("roles", draft.roles.filter((other) => other !== name)); board.redraw(); }, half - 60)), { gap: 12, space: 9, line: 9 });
            },
            (to) => {
              to.text("기술", { bold: true });
              const pick = (ids: string[]) => {
                change("technology_ids", ids);
                board.redraw();
              };
              to.put(techSelect(scene, board, technologies, draft.technology_ids, pick, half), 6);
              to.row(draft.technology_ids.map((id) => new Tag(scene, nameOf(technologies, id), () => pick(draft.technology_ids.filter((other) => other !== id)))), { gap: 12, space: 9, line: 9 });
            },
          );
          inner.row([new Button(scene, post ? "고치기" : "게시판에 붙이기", () => void submit(), { look: "main" }), new Button(scene, "취소", () => void board.back())], { gap: 36 });
        });
        flow.middle(sheet.box);
      },
    };
  };
