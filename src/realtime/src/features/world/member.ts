import type { Client, Room } from "@colyseus/core";
import type { MoveInput } from "../../../../shared/types/contracts.js";
import type { Sitting } from "../study/study.js";
import type { Player } from "./state.js";

export interface Member {
  userId: string;
  client: Client;
  mapKey: string;
  player: Player;
  input: MoveInput | null;
  inputAt: number;
  sitting: Sitting | null;
  held: ReturnType<Room["allowReconnection"]> | null;
  gone: boolean;
  refreshing: boolean;
  stale: boolean;
}

export function tell(member: Member, type: string, message: unknown) {
  if (!member.gone) member.client.send(type, message);
}
