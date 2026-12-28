import { realtime } from "../realtime";
import type { StudyEndResult } from "@shared/types/contracts";
import type { Link } from "../net/link";

export function watchStudy(link: Link, say: (words: string) => void, paid: (points: number) => void) {
  link.events
    .on("study_ended", ({ minutes, earned_points, bonus_points, points }: StudyEndResult) => {
      paid(points);
      const bonus = bonus_points ? ` 그중 ${bonus_points}포인트는 음료 덕분입니다.` : "";
      say(earned_points ? `${minutes}분 공부해서 ${earned_points}포인트를 얻었습니다.${bonus}` : "공부 모드를 끝냈습니다. 1분부터 포인트를 얻습니다.");
    })
    .on("study_end_failed", () => say("공부 기록을 저장하지 못했습니다."))
    .on("reseated", () => say("연결이 끊겨 공부를 새로 시작했습니다."))
    .on("unseated", () => say("연결이 끊겨 공부가 끝났습니다. 다시 앉아 주세요."));
}

export function endStudy(link: Link) {
  const { studying } = link;
  link.rise();
  if (!studying) return Promise.resolve();
  return new Promise<void>((resolve) => {
    const done = () => {
      window.clearTimeout(timer);
      link.events.off("study_ended", done).off("study_end_failed", done);
      resolve();
    };
    const timer = window.setTimeout(done, realtime.django_timeout_ms);
    link.events.on("study_ended", done).on("study_end_failed", done);
  });
}
