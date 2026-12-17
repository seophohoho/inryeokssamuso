import type { ParticipationStatus, StudentSummary } from "@shared/types/contracts";
import type { StudentSearch } from "../data/server";
import { paper, text } from "../ui/flow";
import { Select } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Draw } from "./board";
import { browse, SIX } from "./browse";
import { letterButton, nameOf, placeOf, sorted, stateRow, tagBox, techNames, works, type Letter } from "./parts";
import { loadChoices, techSelect } from "./posts";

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
  (id: string): Draw =>
  async (board) => {
    const student = await board.guild.student(id);
    const busy = isBusy(student);
    const letter: Letter = { words: "MatterMost 보내기", send: () => board.guild.contactStudent(id), off: busy, state: "fresh" };
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, busy ? "card_old" : "card", WIDE, 36, (inner) => {
          inner.text(student.nickname, { size: SIZE.title, bold: true });
          stateRow(inner, JOINING[student.participation_status], null, busy, 12);
          inner.text(student.introduction ?? "소개가 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("소속", placeOf(student), { label: 162 });
          inner.pair("Mattermost", student.mattermost_username ?? "-", { label: 162 });
          inner.pair("희망 직무", listed(student.desired_roles), { label: 162 });
          inner.pair("관심 분야", listed(student.interest_domains), { label: 162 });
          if (student.technologies.length) inner.pair("기술", tagBox(scene, inner.width - 162, techNames(student.technologies)), { label: 162 });
          works(inner, student.projects);
          if (busy) inner.put(text(scene, "지금은 팀 제안을 받지 않습니다.", { size: SIZE.small, width: inner.width, align: "center" }), 36);
          inner.middle(letterButton(scene, board, letter), busy ? 12 : 36);
        });
        flow.put(sheet.box);
      },
    };
  };
