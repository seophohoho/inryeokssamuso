import affiliations from "@shared/config/affiliations.json";
import type { Me, Profile as ProfileData } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { stateRow, tagBox, techNames, works } from "../board/parts";
import { JOINING } from "../board/students";
import { fetchProfile } from "../data/server";
import { paper, trouble, waiting, type Flow } from "../ui/flow";
import { SIZE } from "../ui/theme";
import { WIDE } from "../ui/window";

const LABEL = 162;

function placeOf({ campus, cohort, class_no }: ProfileData) {
  const name = affiliations.campuses.find(({ campus_code }) => campus_code === campus)?.name;
  return [name, cohort && `${cohort}기`, class_no && `${class_no}반`].filter(Boolean).join(" ") || "-";
}

export class Profile {
  private found: ProfileData | null | undefined;
  private problem = "";
  private job: Promise<void> | null = null;

  constructor(
    private readonly me: Me,
    private readonly changed: () => void,
  ) {}

  draw(flow: Flow) {
    this.job ??= this.load();
    if (this.problem) return trouble(flow, this.problem, "다시 시도", () => this.retry());
    if (this.found === undefined) return waiting(flow);
    this.sheet(flow, this.found);
  }

  private retry() {
    this.problem = "";
    this.job = null;
    this.changed();
  }

  private async load() {
    try {
      this.found = await fetchProfile();
    } catch (error) {
      this.problem = describeError(error).message;
    }
    this.changed();
  }

  private sheet(flow: Flow, profile: ProfileData | null) {
    const { scene } = flow;
    const listed = (names: string[]) => names.join(", ") || "-";
    const made = paper(scene, "card", WIDE, 36, (inner) => {
      inner.text("프로필", { size: SIZE.body, bold: true });
      inner.text(this.me.nickname, { size: SIZE.title, bold: true }, 15);
      if (profile) stateRow(inner, JOINING[profile.participation_status], null, false, 12);
      inner.text(profile ? (profile.introduction ?? "소개가 없습니다.") : "아직 등록한 프로필이 없습니다.", {}, 30);
      inner.y += 30;
      inner.pair("Mattermost", this.me.mattermost_username, { label: LABEL });
      if (!profile) return;
      inner.pair("소속", placeOf(profile), { label: LABEL });
      inner.pair("희망 직무", listed(profile.desired_roles), { label: LABEL });
      inner.pair("관심 분야", listed(profile.interest_domains), { label: LABEL });
      if (profile.technologies.length) inner.pair("기술", tagBox(scene, inner.width - LABEL, techNames(profile.technologies)), { label: LABEL });
      works(inner, profile.projects);
    });
    flow.put(made.box);
  }
}
