import { CloseCode, Room, ServerError, type AuthContext, type Client } from "@colyseus/core";
import { StateView } from "@colyseus/schema";
import { COMPASS, ridden, type Sip } from "../../../../shared/logic/room.js";
import type { ActiveDrink, ChatSend, InternalCharacter, MapTravel, Pet, PopularityVote, SeatTake, TicketClaims, TimeSyncRequest } from "../../../../shared/types/contracts.js";
import { realtimeConfig } from "../../config.js";
import { callDjango } from "../../shared/djangoClient.js";
import { recordError } from "../../shared/errorLog.js";
import { Chat } from "../chat/chat.js";
import { doorTo, halt, move, remember, rest, rested, swapMount } from "../movement/movement.js";
import { recallPosition, savePositions } from "../movement/positions.js";
import { Leash } from "../pets/pets.js";
import { vote } from "../popularity/popularity.js";
import { Seating } from "../study/study.js";
import { weatherNow } from "../weather/weather.js";
import { ENTRANCE, maps } from "./maps.js";
import { tell, type Member } from "./member.js";
import { forget, isElsewhere, takeOver } from "./presence.js";
import { MapState, Player, Weather, WorldState, toOutfit } from "./state.js";
import { readTicket } from "./ticket.js";

const sipOf = (drink: ActiveDrink | undefined): Sip => ({ drink_key: drink?.drink_key ?? "", drink_until: drink?.until ? Date.parse(drink.until) : 0 });

interface JoinOptions {
  ticket?: unknown;
  tab_id?: unknown;
  resume?: unknown;
}

const NETWORK_DROPS: number[] = [CloseCode.ABNORMAL_CLOSURE, CloseCode.MAY_TRY_RECONNECT];

export class WorldRoom extends Room<{ state: WorldState }> {
  maxClients = realtimeConfig.channel_capacity;
  autoDispose = false;

  private members = new Map<string, Member>();
  private leaving = new Set<Promise<unknown>>();
  private seating = new Seating();
  private forecast: ReturnType<typeof weatherNow> = null;
  private chat!: Chat;

  static async onAuth(_token: string, options: JoinOptions, _context: AuthContext) {
    const claims = await readTicket(options?.ticket);
    if (options.resume === true && isElsewhere(claims.sub, options.tab_id)) throw new ServerError(realtimeConfig.close_codes.session_replaced, "replaced");
    return claims;
  }

  onCreate({ channel_no = 1 }: { channel_no?: number } = {}) {
    const state = new WorldState();
    state.channel_no = channel_no;
    for (const key of maps.keys()) state.maps.set(key, new MapState());
    this.state = state;
    this.chat = new Chat(this, channel_no);
    void this.setMetadata({ channel_no });
    this.listen("move_report", (member, message) => {
      move(member, message, Date.now());
      member.leash?.follow();
    });
    this.listen("chat_send", (member, message) => this.chat.send(member, message as ChatSend));
    this.listen("seat_take", (member, message) => this.sit(member, (message as SeatTake | null)?.seat_id));
    this.listen("seat_leave", (member) => void this.seating.leave(member, this.mapOf(member)));
    this.listen("map_travel", (member, message) => this.travel(member, (message as MapTravel | null)?.map_key));
    this.listen("popularity_vote", (member, message) => vote(member, this.mapOf(member), message as PopularityVote | null));
    this.listen("character_changed", (member) => void this.refresh(member));
    this.listen("time_sync_request", (member, message) => {
      tell(member, "time_sync_result", { client_sent: (message as TimeSyncRequest | null)?.client_sent, server_now: Date.now() });
    });
    this.setSimulationInterval(() => {
      const now = Date.now();
      this.lookUp();
      for (const member of this.members.values()) {
        rest(member, now);
        this.perch(member, now);
        member.leash?.follow();
        member.leash?.walk(now);
      }
      this.broadcastPatch();
    }, realtimeConfig.patch_rate_ms);
    this.patchRate = 0;
  }

  onJoin(client: Client, options: JoinOptions, claims: TicketClaims) {
    takeOver(claims.sub, {
      tabId: options.tab_id,
      evict: () => {
        const old = this.members.get(client.sessionId);
        if (!old) return;
        void this.remove(old);
        if (old.held) old.held.reject(false);
        else old.client.leave(realtimeConfig.close_codes.session_replaced);
      },
      tell: (type, message) => {
        const member = this.members.get(client.sessionId);
        if (member) tell(member, type, message);
      },
    });
    const saved = recallPosition(claims.sub) ?? claims.position;
    const at = saved && maps.has(saved.map_key) && saved.direction in COMPASS ? saved : ENTRANCE;
    const now = Date.now();
    const player = new Player().assign({
      user_id: claims.sub,
      nickname: claims.nickname,
      avatar_key: claims.avatar_key,
      skin_color: claims.skin_color,
      outfit: toOutfit(claims.outfit),
      x: at.x,
      y: at.y,
      direction: at.direction,
      heading: at.direction,
      moving: false,
      run: false,
      moved_at: now,
      epoch: 0,
      ...sipOf(claims.active_drink),
    });
    const member: Member = { userId: claims.sub, client, mapKey: at.map_key, player, pace: rested(), reportedAt: now, sitting: null, leash: null, held: null, gone: false, refreshing: false, stale: false };
    this.members.set(client.sessionId, member);
    this.mapOf(member).players.set(member.userId, player);
    this.bring(member, claims.pet ?? null);
    client.view = new StateView();
    client.view.add(this.mapOf(member));
  }

  onDrop(client: Client, code?: number) {
    const member = this.members.get(client.sessionId);
    if (!member || !NETWORK_DROPS.includes(code!)) return;
    halt(member, Date.now());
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

  private lookUp() {
    const forecast = weatherNow();
    if (!forecast || forecast === this.forecast) return;
    this.forecast = forecast;
    this.state.weather ??= new Weather();
    this.state.weather.assign(forecast);
  }

  private remove(member: Member) {
    member.gone = true;
    this.members.delete(member.client.sessionId);
    const map = this.mapOf(member);
    const ended = this.seating.leave(member, map);
    map.players.delete(member.userId);
    map.pets.delete(member.userId);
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
    from.pets.delete(member.userId);
    member.client.view!.remove(from);
    halt(member, Date.now());
    member.mapKey = mapKey;
    member.player = member.player.clone();
    member.player.assign({ x: trip.x, y: trip.y, direction: trip.facing, heading: trip.facing, epoch: member.player.epoch + 1 });
    const to = this.mapOf(member);
    to.players.set(member.userId, member.player);
    const { leash } = member;
    member.leash = null;
    if (leash) this.bring(member, { pet_key: leash.pet.pet_key, nickname: leash.pet.nickname });
    member.client.view!.add(to);
    remember(member);
  }

  private bring(member: Member, pet: Pet | null) {
    const { pets } = this.mapOf(member);
    if (pet && member.leash) return member.leash.name(pet);
    member.leash = pet && new Leash(maps.get(member.mapKey)!, member.player, pet, Date.now());
    this.perch(member, Date.now());
    if (member.leash) pets.set(member.userId, member.leash.pet);
    else pets.delete(member.userId);
  }

  private perch(member: Member, now: number) {
    const { leash, player, sitting } = member;
    leash?.carry(!!ridden(player.outfit) || (!!sitting && this.mapOf(member).seats.has(sitting.seatId)), now);
  }

  private async refresh(member: Member) {
    member.stale = true;
    if (member.refreshing) return;
    member.refreshing = true;
    while (member.stale && !member.gone) {
      member.stale = false;
      try {
        const { nickname, avatar_key, skin_color, outfit, active_drink, pet } = await callDjango<InternalCharacter>("GET", `/characters/${member.userId}`);
        member.player.nickname = nickname;
        member.player.avatar_key = avatar_key;
        member.player.skin_color = skin_color;
        const from = ridden(member.player.outfit);
        member.player.outfit = toOutfit(outfit);
        if (from !== ridden(member.player.outfit)) swapMount(member, from, Date.now());
        Object.assign(member.player, sipOf(active_drink));
        if (!member.gone) this.bring(member, pet ?? null);
      } catch (error) {
        recordError("캐릭터 조회 실패", error, member.userId);
      }
    }
    member.refreshing = false;
  }
}
