import { describeError } from "@/shared/api/errors";
import { endStudy, startStudy } from "../data/server";

export class Study {
  since: number | null = null;
  private job: Promise<string | null> = Promise.resolve(null);
  private last: Promise<unknown> = Promise.resolve();

  constructor(
    private readonly say: (words: string) => void,
    private readonly paid: (points: number) => void,
  ) {}

  get done() {
    return this.last;
  }

  toggle() {
    if (this.since === null) this.start();
    else this.stop();
  }

  start() {
    if (this.since !== null) return;
    const since = Date.now();
    this.since = since;
    this.job = this.last.then(startStudy).then(
      ({ id }) => id,
      (error: unknown) => {
        if (this.since === since) this.since = null;
        this.say(describeError(error).message);
        return null;
      },
    );
    this.last = this.job;
  }

  stop(leaving = false) {
    if (this.since === null) return;
    this.since = null;
    this.last = this.job
      .then((id) => (id ? endStudy(id, leaving) : null))
      .then(
        (result) => {
          if (!result) return;
          this.paid(result.points);
          this.say(result.earned_points ? `${result.minutes}분 공부해서 ${result.earned_points}포인트를 얻었습니다.` : "공부 모드를 끝냈습니다. 1분부터 포인트를 얻습니다.");
        },
        (error: unknown) => this.say(describeError(error).message),
      );
  }
}
