import { CloseCode, Room, type AuthContext, type Client } from "@colyseus/core";
import { StateView } from "@colyseus/schema";
import { COMPASS } from "../../../../shared/logic/room.js";
import type { Character, ChatSend, MapTravel, SeatTake, TicketClaims, TimeSyncRequest } from "../../../../shared/types/contracts.js";
import { realtimeConfig } from "../../config.js";
import { callDjango } from "../../shared/djangoClient.js";
import { Chat } from "../chat/chat.js";
import { doorTo, readInput, remember, step } from "../movement/movement.js";
import { recallPosition, savePositions } from "../movement/positions.js";
import { Seating } from "../study/study.js";
import { ENTRANCE, maps } from "./maps.js";
import { tell, type Member } from "./member.js";
import { forget, takeOver } from "./presence.js";
import { MapState, Player, WorldState, toOutfit } from "./state.js";
import { readTicket } from "./ticket.js";

const TICK_MS = 50;
const NETWORK_DROPS: number[] = [CloseCode.ABNORMAL_CLOSURE, CloseCode.MAY_TRY_RECONNECT];

export class WorldRoom extends Room<{ state: WorldState }> {
  maxClients = realtimeConfig.channel_capacity;
  patchRate = realtimeConfig.patch_rate_ms;
  autoDispose = false;

  private members = new Map<string, Member>();
  private leaving = new Set<Promise<unknown>>();
  private seating = new Seating();
  private chat!: Chat;

  static async onAuth(_token: string, options: { ticket?: unknown }, _context: AuthContext) {
    return readTicket(options?.ticket);
  }

  onCreate({ channel_no = 1 }: { channel_no?: number } = {}) {
    const state = new WorldState();
    state.channel_no = channel_no;
    for (const key of maps.keys()) state.maps.set(key, new MapState());
    this.state = state;
    this.chat = new Chat(this, channel_no);
    void this.setMetadata({ channel_no });
    this.listen("move_input", (member, message) => this.move(member, message));
    this.listen("chat_send", (member, message) => this.chat.send(member, message as ChatSend));
    this.listen("seat_take", (member, message) => this.sit(member, (message as SeatTake | null)?.seat_id));
    this.listen("seat_leave", (member) => void this.seating.leave(member, this.mapOf(member)));
    this.listen("map_travel", (member, message) => this.travel(member, (message as MapTravel | null)?.map_key));
    this.listen("character_changed", (member) => void this.refresh(member));
    this.listen("time_sync_request", (member, message) => {
      tell(member, "time_sync_result", { client_sent: (message as TimeSyncRequest | null)?.client_sent, server_now: Date.now() });
    });
    this.setSimulationInterval((ms) => {
      const now = Date.now();
      for (const member of this.members.values()) step(member, now, ms);
    }, TICK_MS);
  }

  onJoin(client: Client, _options: unknown, claims: TicketClaims) {
    takeOver(claims.sub, () => {
      const old = this.members.get(client.sessionId);
      if (!old) return;
      void this.remove(old);
      if (old.held) old.held.reject(false);
      else old.client.leave(realtimeConfig.close_codes.session_replaced);
    });
    const saved = recallPosition(claims.sub) ?? claims.position;
    const at = saved && maps.has(saved.map_key) && saved.direction in COMPASS ? saved : ENTRANCE;
    const player = new Player().assign({
      user_id: claims.sub,
      nickname: claims.nickname,
      avatar_key: claims.avatar_key,
      skin_color: claims.skin_color,
      outfit: toOutfit(claims.outfit),
      x: at.x,
      y: at.y,
      direction: at.direction,
      moving: false,
      input_seq: 0,
    });
    const member: Member = { userId: claims.sub, client, mapKey: at.map_key, player, input: null, inputAt: 0, sitting: null, held: null, gone: false, refreshing: false, stale: false };
    this.members.set(client.sessionId, member);
    this.mapOf(member).players.set(member.userId, player);
    client.view = new StateView();
    client.view.add(this.mapOf(member));
  }

  onDrop(client: Client, code?: number) {
    const member = this.members.get(client.sessionId);
    if (!member || !NETWORK_DROPS.includes(code!)) return;
    member.input = null;
    const held = this.allowReconnection(client, realtimeConfig.reconnect_window_ms / 1000);
    held.catch(() => {});
    member.held = held;
  }

  onReconnect(client: Client) {
    const member = this.members.get(client.sessionId);
    if (!member) return;
    member.client = client;
    member.held = null;
  }

  async onLeave(client: Client) {
    const member = this.members.get(client.sessionId);
    if (!member) return;
    forget(member.userId);
    await this.remove(member);
  }

  private remove(member: Member) {
    member.gone = true;
    this.members.delete(member.client.sessionId);
    const map = this.mapOf(member);
    const ended = this.seating.leave(member, map);
    map.players.delete(member.userId);
    const done = Promise.all([ended, savePositions([member.userId])]);
    this.leaving.add(done);
    return done.finally(() => this.leaving.delete(done));
  }

  async onDispose() {
    for (const member of [...this.members.values()]) void this.remove(member);
    await Promise.all(this.leaving);
  }

  private listen(type: string, handle: (member: Member, message: unknown) => unknown) {
    this.onMessage(type, (client: Client, message: unknown) => {
      const member = this.members.get(client.sessionId);
      if (member) handle(member, message);
    });
  }

  private mapOf(member: Member) {
    return this.state.maps.get(member.mapKey)!;
  }

  private move(member: Member, message: unknown) {
    const input = readInput(message);
    if (!input) return;
    member.input = input;
    member.inputAt = Date.now();
    member.player.input_seq = input.seq;
  }

  private sit(member: Member, seatId: unknown) {
    if (typeof seatId === "string") this.seating.take(member, this.mapOf(member), seatId);
  }

  private travel(member: Member, mapKey: unknown) {
    if (typeof mapKey !== "string") return;
    const trip = doorTo(member, mapKey);
    if (!trip) return tell(member, "travel_failed", { map_key: mapKey, code: "INVALID_MAP" });
    const from = this.mapOf(member);
    void this.seating.leave(member, from);
    from.players.delete(member.userId);
    member.client.view!.remove(from);
    member.mapKey = mapKey;
    member.input = null;
    member.player = member.player.clone();
    member.player.assign({ x: trip.x, y: trip.y, direction: trip.facing, moving: false });
    const to = this.mapOf(member);
    to.players.set(member.userId, member.player);
    member.client.view!.add(to);
    remember(member);
  }

  private async refresh(member: Member) {
    member.stale = true;
    if (member.refreshing) return;
    member.refreshing = true;
    while (member.stale && !member.gone) {
      member.stale = false;
      try {
        const { avatar_key, skin_color, outfit } = await callDjango<Character>("GET", `/characters/${member.userId}`);
        member.player.avatar_key = avatar_key;
        member.player.skin_color = skin_color;
        member.player.outfit = toOutfit(outfit);
      } catch (error) {
        console.error("옷차림 조회 실패", member.userId, error);
      }
    }
    member.refreshing = false;
  }
}
