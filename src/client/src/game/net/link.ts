import { Callbacks, Client, type Room } from "@colyseus/sdk";
import * as Phaser from "phaser";
import { realtime } from "../realtime";
import type { GachaTicketGrant, Player, Seat, SeatFailed, TimeSyncResult, WalkingPet, Weather } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { describeError } from "@/shared/api/errors";
import { issueTicket } from "../data/server";
import { fetchChannels } from "./channels";

export type LinkState = "idle" | "joining" | "joined" | "reconnecting" | "replaced" | "lost" | "full" | "failed";

export interface Keyed<T> {
  get(key: string): T | undefined;
  forEach(each: (value: T, key: string) => void): void;
}

export interface LiveMap {
  players: Keyed<Player>;
  seats: Keyed<Seat>;
  pets: Keyed<WalkingPet>;
}

export interface Place {
  mapKey: string;
  player: Player;
}

interface Wish {
  mapKey: string;
  seatId: string;
  rest: boolean;
  again: boolean;
}

export interface MapEvents {
  join(player: Player, userId: string): void;
  change(player: Player, userId: string): void;
  part(userId: string): void;
  take(userId: string, seatId: string): void;
  free(userId: string, seatId: string): void;
  lead(pet: WalkingPet, userId: string): void;
  unleash(userId: string): void;
}

interface Hooks {
  onAdd<T>(instance: object, property: string, handler: (value: T, key: string) => void): () => void;
  onRemove<T>(instance: object, property: string, handler: (value: T, key: string) => void): () => void;
  onChange(instance: object, handler: () => void): () => void;
}

interface LiveState {
  maps: Keyed<LiveMap>;
  weather?: Weather;
}

type Live = Room<any, LiveState>;

const BACKOFF = [1000, 2000, 4000, 8000, 16000];
const RELAYED = ["chat_message", "chat_failed", "study_ended", "study_end_failed", "travel_failed", "popularity_voted", "popularity_failed"];
const FULL = /is locked|already full/;

const codeOf = (error: unknown) => (error as { code?: number } | null)?.code;
const isFull = (error: unknown) => FULL.test(String((error as Error | null)?.message));
const isRefused = (error: unknown) => codeOf(error) === realtime.invalid_ticket || codeOf(error) === realtime.session_replaced;

export class Link {
  readonly events = new Phaser.Events.EventEmitter();
  state: LinkState = "idle";
  channel = 0;
  failure = "";
  private room: Live | null = null;
  private hooks: Hooks | null = null;
  private turn = 0;
  private offset = 0;
  private timer = 0;
  private wish: Wish | null = null;
  private readonly gifts: GachaTicketGrant[] = [];
  private readonly tabId = crypto.randomUUID();

  constructor(private readonly userId: string) {}

  get place(): Place | null {
    return this.room ? this.find(this.room) : null;
  }

  get weather() {
    return this.room?.state?.weather ?? null;
  }

  get seated() {
    let seated = false;
    this.room?.state?.maps?.forEach((map) => map.seats?.forEach((seat) => (seated ||= seat.user_id === this.userId)));
    return seated;
  }

  get studying() {
    let studying = false;
    this.room?.state?.maps?.forEach((map) => map.seats?.forEach((seat) => (studying ||= seat.user_id === this.userId && !!seat.started_at)));
    return studying;
  }

  get wishedSeat() {
    return this.wish?.seatId ?? null;
  }

  map(key: string) {
    return this.room?.state?.maps?.get(key) ?? null;
  }

  watchMap(map: LiveMap, on: MapEvents) {
    const hooks = this.hooks!;
    const watched = new Map<string, () => void>();
    const leashed = new Map<string, () => void>();
    const offs = [
      hooks.onAdd<Seat>(map, "seats", ({ user_id }, seatId) => on.take(user_id, seatId)),
      hooks.onRemove<Seat>(map, "seats", ({ user_id }, seatId) => on.free(user_id, seatId)),
      hooks.onAdd<Player>(map, "players", (player, userId) => {
        on.join(player, userId);
        watched.set(userId, hooks.onChange(player, () => on.change(player, userId)));
      }),
      hooks.onRemove<Player>(map, "players", (_, userId) => {
        watched.get(userId)?.();
        watched.delete(userId);
        on.part(userId);
      }),
      hooks.onAdd<WalkingPet>(map, "pets", (pet, userId) => {
        on.lead(pet, userId);
        leashed.set(userId, hooks.onChange(pet, () => on.lead(pet, userId)));
      }),
      hooks.onRemove<WalkingPet>(map, "pets", (_, userId) => {
        leashed.get(userId)?.();
        leashed.delete(userId);
        on.unleash(userId);
      }),
    ];
    return () => [...offs, ...watched.values(), ...leashed.values()].forEach((off) => off());
  }

  localTime(serverTime: string) {
    return Date.parse(serverTime) - this.offset;
  }

  now() {
    return Date.now() + this.offset;
  }

  send(type: string, body?: object) {
    if (this.state === "joined") this.room?.send(type, body);
  }

  sit(seatId: string, rest: boolean) {
    const { place } = this;
    if (!place) return;
    this.wish = { mapKey: place.mapKey, seatId, rest, again: false };
    this.send("seat_take", { seat_id: seatId });
  }

  rise() {
    this.wish = null;
    this.send("seat_leave");
  }

  async enter(channel: number) {
    this.drop();
    const turn = this.turn;
    this.channel = channel;
    this.set("joining");
    try {
      await this.join(turn, false);
    } catch (error) {
      if (turn === this.turn) this.refuse(error);
    }
  }

  leave() {
    this.drop();
    this.set("idle");
  }

  private drop() {
    this.turn++;
    this.detach()?.leave().catch(() => {});
  }

  private detach() {
    const { room } = this;
    this.room = null;
    window.clearTimeout(this.timer);
    return room;
  }

  private set(state: LinkState) {
    if (this.state === state) return;
    this.state = state;
    if (state === "idle" || state === "replaced") this.wish = null;
    this.events.emit("state", state);
  }

  private async join(turn: number, resume: boolean) {
    const [ticket, channels] = await Promise.all([this.admit(), fetchChannels()]);
    const found = channels.find((item) => item.channel_no === this.channel);
    if (!found) throw new Error("channel");
    if (turn !== this.turn) return;
    const room: Live = await new Client(`${location.origin}/realtime`).joinById(found.room_id, { ticket, tab_id: this.tabId, resume });
    if (turn !== this.turn) {
      room.leave().catch(() => {});
      return;
    }
    this.room = room;
    this.hooks = Callbacks.get(room as unknown as Parameters<typeof Callbacks.get>[0]) as unknown as Hooks;
    this.relay(room);
    room.send("time_sync_request", { client_sent: Date.now() });
    try {
      await this.arrival(room);
    } catch (error) {
      if (this.room === room) this.detach();
      room.leave().catch(() => {});
      throw error;
    }
    if (turn !== this.turn) return;
    this.watch(room);
    this.set("joined");
    this.events.emit("entered");
    this.sitAgain();
    if (this.gifts.length) this.events.emit("gifted", this.gifts.splice(0));
  }

  private sitAgain() {
    const { wish, place } = this;
    if (!wish) return;
    if (place?.mapKey !== wish.mapKey) {
      this.wish = null;
      if (!wish.rest) this.events.emit("unseated");
      return;
    }
    wish.again = true;
    this.send("seat_take", { seat_id: wish.seatId });
  }

  private async admit() {
    const { ticket, gacha_tickets } = await issueTicket();
    this.gifts.push(...gacha_tickets);
    return ticket;
  }

  private relay(room: Live) {
    const mine = () => this.room === room;
    room.onStateChange(() => {
      if (!mine() || this.state !== "joined") return;
      if (this.wish?.again && this.seated) {
        this.wish.again = false;
        if (!this.wish.rest) this.events.emit("reseated");
      }
      this.events.emit("patch");
    });
    room.onMessage("seat_failed", (message: SeatFailed) => {
      if (!mine()) return;
      const wish = this.wish?.seatId === message.seat_id ? this.wish : null;
      if (wish) this.wish = null;
      this.events.emit(wish?.again && !wish.rest ? "unseated" : "seat_failed", message);
    });
    room.onMessage("time_sync_result", ({ client_sent, server_now }: TimeSyncResult) => {
      this.offset = server_now - (client_sent + Date.now()) / 2;
    });
    for (const type of RELAYED) {
      room.onMessage(type, (message: unknown) => {
        if (mine()) this.events.emit(type, message);
      });
    }
  }

  private arrival(room: Live) {
    return new Promise<void>((resolve, reject) => {
      const look = () => {
        if (this.find(room)) done(resolve);
      };
      const gone = (code: number) => done(() => reject(Object.assign(new Error("left"), { code })));
      const timer = window.setTimeout(() => done(() => reject(new Error("timeout"))), realtime.django_timeout_ms);
      const done = (finish: () => void) => {
        window.clearTimeout(timer);
        room.onStateChange.remove(look);
        room.onLeave.remove(gone);
        finish();
      };
      room.onStateChange(look);
      room.onLeave(gone);
      look();
    });
  }

  private watch(room: Live) {
    const mine = () => this.room === room;
    room.onDrop(() => {
      if (!mine() || this.state === "reconnecting") return;
      this.set("reconnecting");
      this.timer = window.setTimeout(() => {
        if (!mine()) return;
        this.detach();
        room.leave().catch(() => {});
        void this.retry(this.turn);
      }, realtime.reconnect_window_ms);
    });
    room.onReconnect(() => {
      if (!mine()) return;
      window.clearTimeout(this.timer);
      room.send("time_sync_request", { client_sent: Date.now() });
      this.set("joined");
      if (this.wish) this.send("seat_take", { seat_id: this.wish.seatId });
      else this.send("seat_leave");
      this.events.emit("resumed");
      this.events.emit("patch");
    });
    room.onLeave((code) => {
      if (!mine()) return;
      this.detach();
      if (code === realtime.session_replaced) this.set("replaced");
      else void this.retry(this.turn);
    });
  }

  private async retry(turn: number) {
    this.set("reconnecting");
    for (const wait of BACKOFF) {
      await new Promise((resolve) => window.setTimeout(resolve, wait));
      if (turn !== this.turn) return;
      try {
        await this.join(turn, true);
        return;
      } catch (error) {
        if (turn !== this.turn) return;
        if (isFull(error) || isRefused(error)) return this.refuse(error);
      }
    }
    this.set("lost");
  }

  private refuse(error: unknown) {
    if (codeOf(error) === realtime.session_replaced) return this.set("replaced");
    if (isFull(error)) return this.set("full");
    if (codeOf(error) === realtime.invalid_ticket) this.failure = "입장권이 만료됐거나 올바르지 않습니다.";
    else this.failure = error instanceof ApiRequestError ? describeError(error).message : "서버에 들어가지 못했습니다.";
    this.set("failed");
  }

  private find(room: Live) {
    let found: Place | null = null;
    room.state?.maps?.forEach((map, mapKey) => {
      const player = map.players?.get(this.userId);
      if (player) found = { mapKey, player };
    });
    return found as Place | null;
  }
}
