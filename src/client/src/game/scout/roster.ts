import type { StudentSummary } from "@shared/types/contracts";
import { fetchStudent } from "../data/server";
import type { Recruit } from "./dossier";

const WHO = ["교육생", "팀원", "사람", "멤버", "동료", "개발자"];
const WANT = ["찾", "추천", "구해", "구하", "보여", "소개", "알려"];
const SEARCHES = ["teammate", "student"];

export const wantsPeople = (question: string) => WHO.some((word) => question.includes(word)) && WANT.some((word) => question.includes(word));

export class Roster {
  searched = false;
  settled = false;
  private readonly jobs = new Map<string, Promise<Recruit>>();
  private settle!: (cast: Promise<Recruit[]>) => void;
  readonly cast = new Promise<Recruit[]>((done) => (this.settle = done));

  get size() {
    return this.jobs.size;
  }

  seek(tool: string) {
    if (SEARCHES.some((key) => tool.includes(key))) this.searched = true;
  }

  add(students: StudentSummary[]) {
    for (const student of students) {
      if (this.jobs.has(student.user_id)) continue;
      this.jobs.set(
        student.user_id,
        fetchStudent(student.user_id).catch((): Recruit => ({ ...student, photo_url: student.photo_url ?? null, introduction: null })),
      );
    }
  }

  close() {
    this.settled = true;
    this.settle(Promise.all(this.jobs.values()));
  }
}
