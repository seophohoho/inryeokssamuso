import type { ParticipationStatus, StudentDetail, StudentSummary, Technology } from "@shared/types/contracts";
import type { StudentSearch } from "../data/server";
import { paper, text } from "../ui/flow";
import { Select, TAG_TALL } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { Portrait } from "../ui/portrait";
import { SIZE } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Draw } from "./board";
import { browse, SIX } from "./browse";
import { activity, CAMPUSES, CLASSES, COHORTS, letterButton, nameOf, nameplate, placeOf, stateRow, tagBox, techNames, techOptions, works, type Letter } from "./parts";
import { allChoices, optionsOf } from "./picker";

const TITLE = "교육생 목록 게시판";
const TECH = "사용 기술";
const TECHS_SHOWN = 8;
const NAME = 105;
const FACE = 66;
const LABEL = 162;

const JOINING: Record<ParticipationStatus, string> = { SEEKING: "팀 구하는 중", IN_TEAM: "팀 있음", NOT_SEEKING: "구하지 않음" };

const anyStudent = (): StudentSearch => ({
  keyword: "",
  participation_status: "SEEKING",
  desired_role: "",
  campus: "",
  cohort: "",
  class_no: "",
  interest_domain: "",
  technology_ids: [],
  sort: "",
  page: 1,
  size: SIX,
});
const listed = (names: string[]) => names.join(", ") || "-";
const briefly = (technologies: Technology[], wanted: string[]) => {
  const isWanted = ({ id }: Technology) => wanted.includes(id);
  const names = techNames([...technologies.filter(isWanted), ...technologies.filter((one) => !isWanted(one))]);
  return names.length > TECHS_SHOWN ? [...names.slice(0, TECHS_SHOWN), "..."] : names;
};

export const studentList: Draw = async (board) => {
  const search = board.remember("students", anyStudent);
  const { roles, domains, technologies } = await allChoices(board);
  const parts = await browse<StudentSearch, StudentSummary>(board, {
    search,
    tools: {
      fresh: anyStudent,
      hint: "닉네임, 소개, 프로젝트로 찾기",
      filters: (scene, set) => {
        const { place } = board.shell;
        const one = (key: "desired_role" | "campus" | "cohort" | "class_no" | "interest_domain", name: string, options: Option[]) =>
          new Select(scene, place, [["", `모든 ${name}`], ...options], search[key], (value) => set(key, value));
        const rest = techOptions(technologies.filter(({ id }) => !search.technology_ids.includes(id)));
        return [
          one("desired_role", "직무", optionsOf(roles)),
          one("campus", "캠퍼스", CAMPUSES),
          one("cohort", "기수", COHORTS),
          one("class_no", "반", CLASSES),
          one("interest_domain", "분야", optionsOf(domains)),
          new Select(scene, place, rest, "", (id) => set("technology_ids", [...search.technology_ids, id]), { title: "기술" }),
        ];
      },
      chips: (set) => search.technology_ids.map((id) => ({ name: nameOf(technologies, id), erase: () => set("technology_ids", search.technology_ids.filter((other) => other !== id)) })),
    },
    load: (wanted) => board.guild.findStudents(wanted),
    none: "조건에 맞는 교육생이 없습니다.",
    card: (scene, student) => ({
      title: student.nickname,
      face: new Portrait(scene, student.nickname, student.photo_url, FACE),
      old: false,
      open: () => void board.go(studentDetail(student.user_id)),
      fill: (flow) => {
        const look = { label: NAME, size: SIZE.small };
        flow.pair("소속", placeOf(student), { ...look, gap: 9 });
        flow.pair("희망 직무", listed(student.desired_roles), { ...look, gap: 3 });
        flow.pair("관심 분야", listed(student.interest_domains), { ...look, gap: 3 });
        if (student.technologies.length) flow.pair(TECH, tagBox(scene, flow.width - NAME, briefly(student.technologies, search.technology_ids)), { ...look, gap: 6, line: TAG_TALL });
      },
    }),
  });
  return { title: TITLE, calm: "", ...parts };
};

export const studentDetail =
  (id: string, { title = TITLE, known }: { title?: string; known?: StudentDetail } = {}): Draw =>
  async (board) => {
    const student = known ?? (await board.guild.student(id));
    const busy = student.participation_status !== "SEEKING";
    const shelf = { open: false };
    const letter: Letter = { words: "MatterMost 보내기", send: () => board.guild.contactStudent(id), off: busy, state: "fresh" };
    return {
      title,
      calm: "",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, busy ? "card_old" : "card", WIDE, 36, (inner) => {
          nameplate(inner, student.nickname, student.photo_url, student.github?.login ?? null);
          stateRow(inner, JOINING[student.participation_status], null, busy, 12);
          inner.text(student.introduction ?? "소개가 없습니다.", {}, 30);
          inner.y += 30;
          inner.pair("인기도", String(student.popularity), { label: LABEL });
          inner.pair("소속", placeOf(student), { label: LABEL });
          inner.pair("Mattermost", student.mattermost_username ?? "-", { label: LABEL });
          inner.pair("희망 직무", listed(student.desired_roles), { label: LABEL });
          inner.pair("관심 분야", listed(student.interest_domains), { label: LABEL });
          if (student.technologies.length) inner.pair(TECH, tagBox(scene, inner.width - LABEL, techNames(student.technologies)), { label: LABEL });
          works(inner, student.projects);
          if (student.github) activity(inner, board, student.github, shelf);
          if (busy) inner.put(text(scene, "지금은 팀 제안을 받지 않습니다.", { size: SIZE.small, width: inner.width, align: "center" }), 36);
          inner.middle(letterButton(scene, board, letter), busy ? 12 : 36);
        });
        flow.put(sheet.box);
      },
    };
  };
