import type { PopularityFailed, PopularityVoted, VoteValue } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import type { Link } from "../net/link";

const FAILS: Record<PopularityFailed["code"], string> = {
  SELF_VOTE: "자신의 인기도는 바꿀 수 없습니다.",
  NOT_HERE: "같은 곳에 있는 사람의 인기도만 바꿀 수 있습니다.",
  TOO_FAST: "앞서 누른 인기도를 처리하는 중입니다.",
  VOTE_COOLDOWN: "아직 다시 할 수 없습니다.",
  VOTE_FAILED: "인기도를 바꾸지 못했습니다.",
};

const refusal = (code: PopularityFailed["code"], message = FAILS[code]) => new ApiRequestError(409, { code, message });

export type Vote = (value: VoteValue) => Promise<number>;

export function voteFor(link: Link, target: string): Vote {
  return (value) =>
    new Promise((resolve, reject) => {
      const id = crypto.randomUUID();
      const settle = (finish: () => void) => {
        link.events.off("popularity_voted", voted).off("popularity_failed", failed).off("state", cut);
        finish();
      };
      const voted = ({ client_vote_id, popularity }: PopularityVoted) => {
        if (client_vote_id === id) settle(() => resolve(popularity));
      };
      const failed = ({ client_vote_id, code, message }: PopularityFailed) => {
        if (client_vote_id === id) settle(() => reject(refusal(code, message)));
      };
      const cut = () => settle(() => reject(refusal("VOTE_FAILED")));
      link.events.on("popularity_voted", voted).on("popularity_failed", failed).on("state", cut);
      link.send("popularity_vote", { client_vote_id: id, target_id: target, value });
    });
}
