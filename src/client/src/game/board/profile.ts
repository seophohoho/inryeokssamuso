import type { CampusCode, ClassNo, Cohort, Me, Profile, ProfileInput, Project, ProjectInput } from "@shared/types/contracts";
import { Button } from "../ui/button";
import { paper, type Flow } from "../ui/flow";
import { Select, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { SIZE, SOFT } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Board, Draw, Wrong } from "./board";
import { CAMPUSES, CLASSES, COHORTS, entry, placeOf, tagBox, techNames, works } from "./parts";
import { allChoices, optionsOf, Picker } from "./picker";

const TITLE = "설정";
const LABEL = 162;
const MOST = 10;

const listed = (names: string[]) => names.join(", ") || "-";

export const profilePage =
  (me: Me): Draw =>
  async (board) => {
    const profile = await board.guild.profile();
    const state = { armed: "" };
    return {
      title: TITLE,
      calm: "",
      body: (flow) => {
        const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
          inner.text(me.nickname, { size: SIZE.title, bold: true });
          if (profile) mine(inner, board, me, profile, state);
          else inner.text("아직 등록한 프로필이 없습니다.", {}, 30);
          const edit = new Button(inner.scene, profile ? "프로필 수정" : "프로필 만들기", () => void board.go(profileForm(profile)), { look: "main" });
          const add = new Button(inner.scene, "프로젝트 추가", () => void board.go(projectForm(null)));
          inner.row(profile ? [edit, add] : [edit], { gap: 36, align: "center" });
        });
        flow.put(sheet.box);
      },
    };
  };

function mine(flow: Flow, board: Board, me: Me, profile: Profile, state: { armed: string }) {
  const { scene } = flow;
  const seeking = profile.participation_status === "SEEKING";
  const turn = (on: boolean) => void board.act(() => board.guild.setSeeking(on), on ? "이제 팀 제안을 받습니다." : "이제 팀 제안을 받지 않습니다.");
  flow.put(new Toggle(scene, "팀 제안 받기", seeking, turn), 9);
  flow.text(seeking ? "팀원 찾기 게시판에 보이고 Mattermost로 연락을 받습니다." : "팀원 찾기 게시판에 보이지 않고 연락도 받지 않습니다.", { size: SIZE.small, color: SOFT });
  flow.text(profile.introduction ?? "소개가 없습니다.", {}, 24);
  flow.y += 24;
  flow.pair("소속", placeOf(profile), { label: LABEL });
  flow.pair("Mattermost", me.mattermost_username, { label: LABEL });
  flow.pair("희망 직무", listed(profile.desired_roles), { label: LABEL });
  flow.pair("관심 분야", listed(profile.interest_domains), { label: LABEL });
  if (profile.technologies.length) flow.pair("기술", tagBox(scene, flow.width - LABEL, techNames(profile.technologies)), { label: LABEL });
  works(flow, profile.projects, (project) => {
    const armed = state.armed === project.id;
    const remove = () => {
      if (armed) return void board.act(() => board.guild.removeProject(project.id), "프로젝트를 지웠습니다.");
      state.armed = project.id;
      board.redraw();
    };
    return [
      new Button(scene, "수정", () => void board.go(projectForm(project)), { size: SIZE.small, height: 45 }),
      new Button(scene, armed ? "한 번 더 누르면 삭제" : "삭제", remove, { size: SIZE.small, height: 45, look: armed ? "red" : "wood" }),
    ];
  });
}

const profileForm =
  (profile: Profile | null): Draw =>
  async (board) => {
    const { roles, domains, technologies } = await allChoices(board);
    const draft: ProfileInput = {
      introduction: profile?.introduction ?? null,
      participation_status: profile?.participation_status ?? "SEEKING",
      campus: profile?.campus ?? null,
      cohort: profile?.cohort ?? null,
      class_no: profile?.class_no ?? null,
      desired_roles: profile?.desired_roles ?? [],
      interest_domains: profile?.interest_domains ?? [],
      technology_ids: profile?.technologies.map(({ id }) => id) ?? [],
    };
    let wrong: Wrong = {};

    const change = <K extends keyof ProfileInput>(key: K, value: ProfileInput[K]) => {
      draft[key] = value;
      board.dirty = true;
    };
    const choose = <K extends keyof ProfileInput>(key: K, value: ProfileInput[K]) => {
      change(key, value);
      board.redraw();
    };
    const pickers = [
      new Picker({ title: "희망 직무", known: optionsOf(roles), picked: draft.desired_roles, change: (picked) => choose("desired_roles", picked), free: true, most: MOST }),
      new Picker({ title: "관심 분야", known: optionsOf(domains), picked: draft.interest_domains, change: (picked) => choose("interest_domains", picked), free: true, most: MOST }),
      new Picker({ title: "기술", known: technologies.map(({ id, name }): Option => [id, name]), picked: draft.technology_ids, change: (picked) => choose("technology_ids", picked) }),
    ];
    const submit = () => {
      for (const picker of pickers) picker.settle();
      void board.act(() => board.guild.saveProfile(draft), "프로필을 저장했습니다.", () => board.back(), (fields) => (wrong = fields));
    };

    const belong = (flow: Flow) => {
      const wide = Math.floor((flow.width - 24) / 3);
      const columns: [string, Option[], string, (value: string) => void][] = [
        ["캠퍼스", CAMPUSES, draft.campus ?? "", (value) => choose("campus", (value || null) as CampusCode | null)],
        ["기수", COHORTS, String(draft.cohort ?? ""), (value) => choose("cohort", (Number(value) || null) as Cohort | null)],
        ["반", CLASSES, String(draft.class_no ?? ""), (value) => choose("class_no", (Number(value) || null) as ClassNo | null)],
      ];
      const ends = columns.map(([title, options, value, done], i) => {
        const column = flow.column(i * (wide + 12), wide, 24);
        column.text(title, { bold: true });
        column.put(new Select(flow.scene, board.shell.place, [["", "선택 안 함"], ...options], value, done, { width: wide }), 6);
        return column.y;
      });
      flow.y = Math.max(...ends);
    };

    return {
      title: TITLE,
      calm: "적은 내용은 다른 교육생에게 보입니다.",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, "card", WIDE, 36, (inner) => {
          inner.text(profile ? "프로필 수정" : "프로필 만들기", { size: SIZE.title, bold: true });
          entry(inner, "소개", { height: 120, area: true, max: 1000, hint: "어떤 일을 잘하고 무엇을 하고 싶은지 적어 주세요.", value: draft.introduction ?? "", onChange: (words) => change("introduction", words || null) }, wrong.introduction);
          belong(inner);
          for (const picker of pickers) picker.draw(inner, board.shell);
          inner.row([new Button(scene, "저장", submit, { look: "main" }), new Button(scene, "취소", () => void board.back())], { gap: 36, align: "center" });
        });
        flow.put(sheet.box);
      },
    };
  };

const projectForm =
  (project: Project | null): Draw =>
  (board) => {
    const draft = {
      title: project?.title ?? "",
      role: project?.role ?? "",
      description: project?.description ?? "",
      started_on: project?.started_on ?? "",
      ended_on: project?.ended_on ?? "",
      url: project?.url ?? "",
    };
    let wrong: Wrong = {};

    const submit = () => {
      const value: ProjectInput = {
        ...draft,
        role: draft.role.trim() || null,
        started_on: draft.started_on.trim() || null,
        ended_on: draft.ended_on.trim() || null,
        url: draft.url.trim() || null,
      };
      void board.act(() => board.guild.saveProject(project?.id ?? null, value), "프로젝트를 저장했습니다.", () => board.back(), (fields) => (wrong = fields));
    };
    const write = (flow: Flow, key: keyof typeof draft, title: string, look: { hint: string; max?: number; area?: boolean; height?: number }) =>
      entry(flow, title, { ...look, value: draft[key], onChange: (words) => { draft[key] = words; board.dirty = true; } }, wrong[key]);

    return {
      title: TITLE,
      calm: "적은 내용은 다른 교육생에게 보입니다.",
      body: (flow) => {
        const { scene } = flow;
        const sheet = paper(scene, "card", WIDE, 36, (inner) => {
          inner.text(project ? "프로젝트 수정" : "프로젝트 추가", { size: SIZE.title, bold: true });
          write(inner, "title", "이름", { hint: "예: 동네 소식 앱", max: 100 });
          write(inner, "role", "맡은 일", { hint: "예: 백엔드", max: 50 });
          write(inner, "description", "설명", { hint: "무엇을 만들었고 어떤 일을 했는지 적어 주세요.", max: 2000, area: true, height: 120 });
          const half = (inner.width - 24) / 2;
          const from = inner.column(0, half);
          const to = inner.column(half + 24, half);
          write(from, "started_on", "시작한 날", { hint: "예: 2026-03-02", max: 10 });
          write(to, "ended_on", "끝난 날", { hint: "예: 2026-05-29", max: 10 });
          inner.y = Math.max(from.y, to.y);
          write(inner, "url", "저장소 주소", { hint: "https://" });
          inner.row([new Button(scene, "저장", submit, { look: "main" }), new Button(scene, "취소", () => void board.back())], { gap: 36, align: "center" });
        });
        flow.put(sheet.box);
      },
    };
  };
