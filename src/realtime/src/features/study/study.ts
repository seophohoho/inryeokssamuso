import { isRest, touches } from "../../../../shared/logic/room.js";
import type { StudyEndResult, StudySession } from "../../../../shared/types/contracts.js";
import { realtimeConfig, seatsConfig } from "../../config.js";
import { callDjango } from "../../shared/djangoClient.js";
import { recordError } from "../../shared/errorLog.js";
import { halt } from "../movement/movement.js";
import { maps } from "../world/maps.js";
import { tell, type Member } from "../world/member.js";
import { tellOnline } from "../world/presence.js";
import { Seat, type MapState } from "../world/state.js";

const seats = new Map(seatsConfig.maps.map(({ map_key, seat_ids }) => [map_key, new Set(seat_ids)]));
const chairs = new Map(
  [...maps].map(([key, room]) => [key, new Map(room.layers.flatMap(({ things }) => things.flatMap((thing) => thing.seats.map((seat) => [seat.id, { thing, rest: isRest(seat) }] as const))))]),
);

function reaches({ mapKey, player }: Member, seatId: string) {
  const chair = chairs.get(mapKey)?.get(seatId)?.thing;
  return !!chair?.boxes[0] && touches({ x: player.x, y: player.y, half: realtimeConfig.ride_half_px }, chair.boxes[0], chair.piece.near ?? 0);
}

const endings = new Map<string, Promise<void>>();

export interface Sitting {
  mapKey: string;
  seatId: string;
  started: Promise<string | null> | null;
}

export class Seating {
  private held = new Set<string>();

  take(member: Member, map: MapState, seatId: string) {
    if (member.sitting) return;
    const { mapKey, userId } = member;
    if (!seats.get(mapKey)?.has(seatId)) return tell(member, "seat_failed", { seat_id: seatId, code: "INVALID_SEAT" });
    if (!reaches(member, seatId)) return tell(member, "seat_failed", { seat_id: seatId, code: "TOO_FAR" });
    const key = `${mapKey}/${seatId}`;
    if (this.held.has(key)) return tell(member, "seat_failed", { seat_id: seatId, code: "SEAT_TAKEN" });
    const sitting: Sitting = { mapKey, seatId, started: null };
    this.held.add(key);
    member.sitting = sitting;
    halt(member, Date.now());
    if (chairs.get(mapKey)?.get(seatId)?.rest) {
      map.seats.set(seatId, new Seat().assign({ user_id: userId }));
      return;
    }
    const start = async () => (member.sitting === sitting ? callDjango<StudySession>("POST", "/study-sessions", { user_id: userId }) : null);
    sitting.started = (endings.get(userId)?.then(start) ?? start()).then(
      (session) => {
        if (!session) return null;
        const { id, started_at } = session;
        if (member.sitting === sitting) map.seats.set(seatId, new Seat().assign({ user_id: userId, started_at }));
        return id;
      },
      (error) => {
        recordError("공부 시작 실패", error, userId);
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
    const { sitting, userId } = member;
    if (!sitting) return Promise.resolve();
    member.sitting = null;
    this.held.delete(`${sitting.mapKey}/${sitting.seatId}`);
    map.seats.delete(sitting.seatId);
    if (!sitting.started) return Promise.resolve();
    const ended = sitting.started.then((id) => (id ? this.end(userId, id) : undefined));
    endings.set(userId, ended);
    return ended.finally(() => {
      if (endings.get(userId) === ended) endings.delete(userId);
    });
  }

  private async end(userId: string, id: string) {
    try {
      const result = await callDjango<StudyEndResult>("PATCH", `/study-sessions/${id}`, { status: "ENDED" });
      tellOnline(userId, "study_ended", result);
    } catch (error) {
      recordError(`공부 끝 저장 실패 (${id})`, error, userId);
      tellOnline(userId, "study_end_failed", { id });
    }
  }
}
