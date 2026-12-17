import type { ContestKind, DateString } from "@shared/types/contracts";

export const kindLabels: Record<ContestKind, string> = {
  CONTEST: "공모전",
  HACKATHON: "해커톤",
  EVENT: "행사",
  OTHER: "기타",
};

export const kindLabel = (kind: ContestKind | null) => (kind ? kindLabels[kind] : "-");

export function applyPeriod(startsOn: DateString | null, endsOn: DateString | null) {
  if (!startsOn && !endsOn) return "-";
  return `${startsOn ?? "-"} ~ ${endsOn ?? "-"}`;
}

export const safeLink = (url: string) => (/^https?:\/\//i.test(url) ? url : null);
