import type { Client, Room } from "@colyseus/core";
import type { Pace } from "../movement/movement.js";
import type { Leash } from "../pets/pets.js";
import type { Sitting } from "../study/study.js";
import type { Player } from "./state.js";

export interface Member {
  userId: string;
  client: Client;
  mapKey: string;
  player: Player;
  pace: Pace;
  reportedAt: number;
  sitting: Sitting | null;
  leash: Leash | null;
  held: ReturnType<Room["allowReconnection"]> | null;
  gone: boolean;
  refreshing: boolean;
  stale: boolean;
}

export function tell(member: Member, type: string, message: unknown) {
  if (!member.gone) member.client.send(type, message);
}
