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

export const listLabel = (items: readonly string[]) => (items.length ? items.join(", ") : null);

export const safeLink = (url: string) => (/^https?:\/\//i.test(url) ? url : null);

export function applyStatus(startsOn: DateString | null, endsOn: DateString | null, now = new Date()) {
  const today = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
  if (endsOn && endsOn < today) return "접수 마감";
  if (startsOn && startsOn > today) return "접수 전";
  if (startsOn || endsOn) return "접수 중";
  return null;
}
