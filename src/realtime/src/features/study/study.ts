import type { StudyEndResult, StudySession } from "../../../../shared/types/contracts.js";
import { seatsConfig } from "../../config.js";
import { callDjango } from "../../shared/djangoClient.js";
import { tell, type Member } from "../world/member.js";
import { Seat, type MapState } from "../world/state.js";

const seats = new Map(seatsConfig.maps.map(({ map_key, seat_ids }) => [map_key, new Set(seat_ids)]));

export interface Sitting {
  mapKey: string;
  seatId: string;
  sessionId: string | null;
  started: Promise<string | null>;
}

export class Seating {
  private held = new Set<string>();

  take(member: Member, map: MapState, seatId: string) {
    if (member.sitting) return;
    const { mapKey, userId } = member;
    if (!seats.get(mapKey)?.has(seatId)) return tell(member, "seat_failed", { seat_id: seatId, code: "INVALID_SEAT" });
    const key = `${mapKey}/${seatId}`;
    if (this.held.has(key)) return tell(member, "seat_failed", { seat_id: seatId, code: "SEAT_TAKEN" });
    const sitting: Sitting = { mapKey, seatId, sessionId: null, started: Promise.resolve(null) };
    this.held.add(key);
    member.sitting = sitting;
    member.player.moving = false;
    sitting.started = callDjango<StudySession>("POST", "/study-sessions", { user_id: userId }).then(
      ({ id, started_at }) => {
        sitting.sessionId = id;
        if (member.sitting === sitting) map.seats.set(seatId, new Seat().assign({ user_id: userId, started_at }));
        return id;
      },
      (error) => {
        console.error("공부 시작 실패", userId, error);
        if (member.sitting === sitting) {
          member.sitting = null;
          this.held.delete(key);
          tell(member, "seat_failed", { seat_id: seatId, code: "STUDY_FAILED" });
        }
        return null;
      },
    );
  }

  leave(member: Member, map: MapState): Promise<void> {
    const { sitting } = member;
    if (!sitting) return Promise.resolve();
    member.sitting = null;
    this.held.delete(`${sitting.mapKey}/${sitting.seatId}`);
    map.seats.delete(sitting.seatId);
    if (sitting.sessionId) return this.end(member, sitting.sessionId);
    return sitting.started.then((id) => (id ? this.end(member, id) : undefined));
  }

  private async end(member: Member, id: string) {
    try {
      const result = await callDjango<StudyEndResult>("PATCH", `/study-sessions/${id}`, { status: "ENDED" });
      tell(member, "study_ended", result);
    } catch (error) {
      console.error("공부 끝 저장 실패", member.userId, id, error);
      tell(member, "study_end_failed", { id });
    }
  }
}
