import type { PopularityFailed, PopularityVote, PopularityVoteRequest, PopularityVoteResult } from "../../../../shared/types/contracts.js";
import { callDjango, DjangoError } from "../../shared/djangoClient.js";
import { recordError } from "../../shared/errorLog.js";
import { tell, type Member } from "../world/member.js";
import type { MapState } from "../world/state.js";

const voting = new Set<string>();

export async function vote(member: Member, map: MapState, message: PopularityVote | null) {
  const { userId } = member;
  const client_vote_id = message?.client_vote_id;
  const target_id = message?.target_id;
  const value = message?.value;
  if (typeof client_vote_id !== "string" || client_vote_id.length > 50 || typeof target_id !== "string" || (value !== 1 && value !== -1)) return;
  const fail = (code: PopularityFailed["code"], words?: string) => tell(member, "popularity_failed", { client_vote_id, code, ...(words && { message: words }) });
  if (target_id === userId) return fail("SELF_VOTE");
  if (!map.players.has(target_id)) return fail("NOT_HERE");
  if (voting.has(userId)) return fail("TOO_FAST");
  voting.add(userId);
  const body: PopularityVoteRequest = { voter_id: userId, target_id, value };
  try {
    const { popularity } = await callDjango<PopularityVoteResult>("POST", "/popularity-votes", body);
    tell(member, "popularity_voted", { client_vote_id, popularity });
  } catch (error) {
    if (error instanceof DjangoError && error.code === "VOTE_COOLDOWN") return fail("VOTE_COOLDOWN", error.words);
    recordError("인기도 저장 실패", error, userId);
    fail("VOTE_FAILED");
  } finally {
    voting.delete(userId);
  }
}
