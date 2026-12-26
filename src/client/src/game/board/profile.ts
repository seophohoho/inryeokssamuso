import type { CampusCode, ClassNo, Cohort, Me, Profile, ProfileInput, Project, ProjectInput } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { choosePhoto, PHOTO_HINT, PhotoError } from "@/shared/photo";
import { CONSENT, GITHUB_CODES } from "../onboarding/script";
import { Button } from "../ui/button";
import { paper, type Flow } from "../ui/flow";
import { Select, Toggle } from "../ui/inputs";
import type { Option } from "../ui/popup";
import { Portrait } from "../ui/portrait";
import { SIZE, SOFT, WINE } from "../ui/theme";
import { WIDE } from "../ui/window";
import type { Board, Draw, Wrong } from "./board";
import { activity, CAMPUSES, CLASSES, COHORTS, consentCard, entry, isCollecting, nameplate, placeOf, tagBox, techNames, techOptions, warn, works } from "./parts";
import { allChoices, optionsOf, Picker } from "./picker";

const TITLE = "프로필";
const LABEL = 162;
const MOST = 10;
const FACE = 120;
const POLL_EVERY = 3000;
const POLL_LIMIT = 60000;

const listed = (names: string[]) => names.join(", ") || "-";
const lasted = (minutes: number) => [minutes >= 60 && `${Math.floor(minutes / 60)}시간`, (minutes % 60 || !minutes) && `${minutes % 60}분`].filter(Boolean).join(" ");

export const profilePage =
  (me: Me): Draw =>
  async (board) => {
    const [profile, link] = await Promise.all([board.guild.profile(), board.guild.github()]);
    const github = profile && link ? (await board.guild.student(me.user_id)).github : null;
    const state = { armed: "" };
    const shelf = { open: false };
    return {
      title: TITLE,
      calm: "",
      poll: isCollecting(link) ? { done: async () => !isCollecting(await board.guild.github()), every: POLL_EVERY, limit: POLL_LIMIT } : undefined,
      body: (flow) => {
        const sheet = paper(flow.scene, "card", WIDE, 36, (inner) => {
          nameplate(inner, me.nickname ?? "", profile?.photo_url ?? null, link?.login ?? null);
          if (profile) mine(inner, board, me, profile, state);
          else inner.text("아직 등록한 프로필이 없습니다.", {}, 30);
          if (github) activity(inner, board, github, shelf, link);
          const edit = new Button(inner.scene, profile ? "프로필 수정" : "프로필 만들기", () => void board.go(profileForm(me, profile)), { look: "main" });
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
  flow.text(seeking ? "교육생 목록 게시판에 보이고 Mattermost로 연락을 받습니다." : "교육생 목록 게시판에 보이지 않고 연락도 받지 않습니다.", { size: SIZE.small, color: SOFT });
  flow.text(profile.introduction ?? "소개가 없습니다.", {}, 24);
  flow.y += 24;
  flow.pair("소속", placeOf(profile), { label: LABEL });
  flow.pair("Mattermost", me.mattermost_username, { label: LABEL });
  flow.pair("인기도", String(profile.popularity), { label: LABEL });
  flow.pair("총 공부 시간", lasted(profile.study_minutes), { label: LABEL });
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
  (me: Me, profile: Profile | null): Draw =>
  async (board) => {
    const [{ roles, domains, technologies }, link] = await Promise.all([allChoices(board), board.guild.github()]);
    const github = { login: link?.login ?? "", consent: Boolean(link), fresh: false };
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
    let face = profile?.photo_url ?? null;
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
      new Picker({ title: "기술", known: techOptions(technologies), picked: draft.technology_ids, change: (picked) => choose("technology_ids", picked) }),
    ];
    const checkGithub = (): Wrong => (github.consent && !github.login ? { github: ["GitHub 인증을 해 주세요."] } : {});
    const submit = () => {
      for (const picker of pickers) picker.settle();
      wrong = checkGithub();
      const [first] = Object.values(wrong);
      if (first) {
        board.redraw();
        board.shell.say(first[0]);
        return;
      }
      const action = github.consent ? (github.fresh ? "connect" : undefined) : link ? "disconnect" : undefined;
      const body: ProfileInput = { ...draft, github: action, github_consent: github.consent };
      let refused: string[] | undefined;
      const save = () =>
        board.guild.saveProfile(body).catch((error: unknown) => {
          if (error instanceof ApiRequestError && GITHUB_CODES.includes(error.body.code)) {
            refused = [error.body.message];
            github.login = link?.login ?? "";
            github.fresh = false;
          }
          throw error;
        });
      void board.act(save, "프로필을 저장했습니다.", () => board.back(), (fields) => (wrong = refused ? { ...fields, github: refused } : fields));
    };
    const authorize = async () => {
      const stayed = board.watch();
      board.dirty = true;
      const { login, failure } = await board.guild.authorizeGithub();
      if (!github.consent) return;
      if (login) {
        github.login = login;
        github.fresh = true;
        delete wrong.github;
      }
      if (!stayed()) return;
      board.redraw();
      board.shell.say(failure ?? "GitHub 인증을 마쳤습니다. 저장하면 연결합니다.");
    };
    const account = (flow: Flow) => {
      const agree = (consent: boolean) => {
        github.consent = consent;
        if (!consent) {
          github.login = link?.login ?? "";
          github.fresh = false;
        }
        delete wrong.github;
        delete wrong.github_consent;
        board.dirty = true;
        board.redraw();
      };
      flow.text("GitHub", { bold: true }, 24);
      flow.put(consentCard(flow.scene, flow.width), 12);
      const words = github.login ? "다른 계정으로 인증" : "GitHub로 인증";
      const verify = new Button(flow.scene, words, () => void authorize(), { icon: "github", off: !github.consent });
      flow.row([new Toggle(flow.scene, CONSENT.label, github.consent, agree), verify], { gap: 6, space: 24 });
      if (github.login) flow.text(`${github.fresh ? "인증한" : "연결한"} 계정: ${github.login}`, {}, 6);
      warn(flow, wrong.github);
      warn(flow, wrong.github_consent);
      if (link && !github.consent) flow.text("저장하면 GitHub 연동을 해제합니다. 수집한 저장소와 잔디가 프로필에서 빠집니다.", { size: SIZE.small, bold: true, color: WINE }, 3);
    };

    const wear = (photo: string | null, preview: string | null) => {
      face = preview;
      delete wrong.photo;
      choose("photo", photo);
    };
    const pick = async () => {
      const stayed = board.watch();
      try {
        const photo = await choosePhoto();
        if (photo && stayed()) wear(photo.data, photo.preview);
      } catch (error) {
        if (!(error instanceof PhotoError)) throw error;
        if (!stayed()) return;
        wrong.photo = [error.message];
        board.redraw();
      }
    };
    const portrait = (flow: Flow) => {
      const { scene } = flow;
      const buttons = [new Button(scene, face ? "사진 바꾸기" : "사진 고르기", () => void pick())];
      if (face) buttons.push(new Button(scene, "사진 지우기", () => wear(null, null)));
      flow.text("프로필 사진", { bold: true }, 24);
      flow.row([new Portrait(scene, me.nickname ?? "", face, FACE), ...buttons], { gap: 6, space: 24 });
      flow.text(PHOTO_HINT, { size: SIZE.small, color: SOFT }, 6);
      warn(flow, wrong.photo);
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
          portrait(inner);
          entry(inner, "소개", { height: 120, area: true, max: 1000, hint: "어떤 일을 잘하고 무엇을 하고 싶은지 적어 주세요.", value: draft.introduction ?? "", onChange: (words) => change("introduction", words || null) }, wrong.introduction);
          belong(inner);
          for (const picker of pickers) picker.draw(inner, board.shell);
          account(inner);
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
