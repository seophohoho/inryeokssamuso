import type * as Phaser from "phaser";
import type { MyPostSummary, ParticipationStatus, StudentDetail, StudentSummary } from "@shared/types/contracts";
import type { StudentSearch } from "../data/server";
import { Button } from "../ui/button";
import { paper } from "../ui/flow";
import { Select } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE } from "../ui/theme";
import { SHEET, SIDE, SPACE, type Board, type Draw } from "./board";
import { browse, SIX } from "./browse";
import { nameOf, sealed, sorted, stateRow, tagBox, techNames, works } from "./parts";
import { loadChoices, message, postDetail, postForm, techSelect } from "./posts";

const TITLE = "팀원 찾기";

export const JOINING: Record<ParticipationStatus, string> = { SEEKING: "팀 구하는 중", IN_TEAM: "팀 있음", NOT_SEEKING: "구하지 않음" };

const anyStudent = (): StudentSearch => ({ keyword: "", desired_role: "", participation_status: "SEEKING", interest_domain: "", technology_ids: [], sort: "latest", page: 1, size: SIX });
const options = (all: string, names: string[]): Option[] => [["", all], ...names.map((name): Option => [name, name])];
const isBusy = ({ participation_status }: Pick<StudentSummary, "participation_status">) => participation_status !== "SEEKING";
const listed = (names: string[]) => names.join(", ") || "-";

export const studentList: Draw = async (board) => {
  const search = board.remember("students", anyStudent);
  const [{ student_roles, interest_domains }, technologies] = await loadChoices(board);
  const parts = await browse<StudentSearch, StudentSummary>(board, {
    search,
    tools: {
      fresh: anyStudent,
      hint: "닉네임, 소개, 프로젝트로 찾기",
      filters: (scene, set, sort) => [
        new Select(scene, board.shell.place, options("모든 직무", sorted(student_roles)), search.desired_role, (value) => set("desired_role", value)),
        new Select(scene, board.shell.place, [["", "모든 상태"], ...Object.entries(JOINING)], search.participation_status, (value) => set("participation_status", value as StudentSearch["participation_status"]), { width: 195 }),
        new Select(scene, board.shell.place, options("모든 분야", sorted(interest_domains)), search.interest_domain, (value) => set("interest_domain", value)),
        techSelect(scene, board, technologies, search.technology_ids, (ids) => set("technology_ids", ids)),
        sort,
      ],
      chips: (set) => search.technology_ids.map((id) => ({ name: nameOf(technologies, id), erase: () => set("technology_ids", search.technology_ids.filter((other) => other !== id)) })),
      sorts: [["latest", "최신순"], ["relevance", "관련도순"]],
    },
    load: (wanted) => board.guild.findStudents(wanted),
    none: "조건에 맞는 교육생이 없습니다.",
    card: (scene, student) => ({
      title: student.nickname,
      old: isBusy(student),
      open: () => void board.go(studentDetail(student.user_id)),
      fill: (flow) => {
        stateRow(flow, JOINING[student.participation_status], null, isBusy(student));
        flow.pair("직무", listed(student.desired_roles), { label: 60, size: SIZE.small, gap: 9 });
        flow.pair("관심", listed(student.interest_domains), { label: 60, size: SIZE.small, gap: 3 });
        if (student.technologies.length) flow.put(tagBox(scene, flow.width, techNames(student.technologies)), 15);
      },
    }),
  });
  return { title: TITLE, calm: "", ...parts };
};

export const studentDetail =
  (id: string, sent: { id: string; post: string } | null = null): Draw =>
  async (board) => {
    const [student, posts] = await Promise.all([board.guild.student(id), board.guild.myOpenPosts()]);
    const state = { message: "", post: posts[0]?.id ?? "" };
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene, y } = flow;
        const old = isBusy(student);
        const sheet = paper(scene, old ? "card_old" : "card", SHEET, 36, (inner) => {
          inner.text(student.nickname, { size: SIZE.title, bold: true });
          stateRow(inner, JOINING[student.participation_status], null, old, 12);
          inner.text(student.introduction ?? "소개가 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("Mattermost", student.mattermost_username ?? "-", { label: 162 });
          inner.pair("희망 직무", listed(student.desired_roles), { label: 162 });
          inner.pair("관심 분야", listed(student.interest_domains), { label: 162 });
          if (student.technologies.length) inner.pair("기술", tagBox(scene, inner.width - 162, techNames(student.technologies)), { label: 162 });
          works(inner, student.projects);
        });
        flow.put(sheet.box);
        const side = sent ? proposed(scene, board, student, sent) : proposing(scene, board, student, posts, state);
        flow.box.add(side.setPosition(flow.x + SHEET + SPACE, y));
        flow.y = Math.max(flow.y, y + side.height);
      },
    };
  };

function proposed(scene: Phaser.Scene, board: Board, student: StudentDetail, sent: { id: string; post: string }) {
  return paper(scene, "card", SIDE, 24, (flow) => {
    sealed(flow, "합류를 제안했습니다", `${student.nickname}님의 답을 기다리는 중입니다.`);
    const cancel = () => void board.act(() => board.guild.cancelProposal(sent.id), "제안을 취소했습니다.", () => board.replace(studentDetail(student.user_id)));
    flow.row([new Button(scene, "모집글 보기", () => void board.go(postDetail(sent.post))), new Button(scene, "제안 취소", cancel)], { gap: 21, align: "center" });
  }).box;
}

function proposing(scene: Phaser.Scene, board: Board, student: StudentDetail, posts: MyPostSummary[], state: { message: string; post: string }) {
  return paper(scene, "card", SIDE, 24, (flow) => {
    flow.text("합류 제안", { size: SIZE.body, bold: true });
    if (!posts.length) {
      flow.text("모집 중인 내 모집글이 있어야 제안할 수 있습니다.", { size: SIZE.small }, 9);
      flow.put(new Button(scene, "모집글 쓰기", () => void board.go(postForm(null)), { look: "main", width: flow.width }), 18);
      return;
    }
    if (isBusy(student)) flow.text("지금은 팀을 구하는 중이 아닙니다.", { size: SIZE.small }, 9);
    flow.text("내 모집글", { size: SIZE.small }, 12);
    const pick = (id: string) => {
      state.post = id;
      board.redraw();
    };
    flow.put(new Select(scene, board.shell.place, posts.map(({ id, title }): Option => [id, title]), state.post, pick, { width: flow.width }), 6);
    message(flow, board, state, "왜 함께하고 싶은지 적어 보세요.");
    const send = () => {
      let made = "";
      const work = async () => {
        made = await board.guild.sendProposal(state.post, student.user_id, state.message);
      };
      void board.act(work, "합류를 제안했습니다.", () => board.replace(studentDetail(student.user_id, { id: made, post: state.post })));
    };
    flow.put(new Button(scene, "합류 제안 보내기", send, { look: "main", width: flow.width }), 18);
  }).box;
}
