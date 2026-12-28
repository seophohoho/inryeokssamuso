import * as Phaser from "phaser";
import { timeOfDay, type TimeOfDay } from "@/shared/timeOfDay";
import type { ActiveDrink, Character, GachaPull, GuideKey, Me, MyItems, MyPets, OnboardingInput, Pet, StudentDetail, Weather } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { fetchMe } from "@/shared/auth/api";
import { Board } from "../board/board";
import { contestList } from "../board/contests";
import { postList } from "../board/posts";
import { profilePage } from "../board/profile";
import { studentDetail, studentList } from "../board/students";
import { itemKey } from "../character/catalog";
import type { ClosetFile, Goods } from "../character/closet";
import { DRINKS, type Drink } from "../character/drinks";
import { lookOf, outfitOf, sameLook, type Look } from "../character/look";
import { createGuild, type Guild } from "../data/guild";
import { buyItem, changeNickname, completeOnboarding, fetchCharacter, fetchActiveDrink, fetchGacha, fetchItems, fetchPets, finishGuide, orderDrink, pullGacha, renamePet, saveCharacter, setActivePet } from "../data/server";
import type { Figure } from "../character/figure";
import { Link } from "../net/link";
import { Keys } from "./keys";
import type { Attire } from "./foliage";
import { keepOptions, recallOptions, type OptionKey, type Options } from "./options";
import { seasonOf, type Season } from "./season";
import { endStudy, watchStudy } from "./study";
import type { Sort } from "./weather";

export type DrawCount = GachaPull["draw_count"];
export type Payment = GachaPull["paid_with"];

export interface Fixed {
  time: TimeOfDay | null;
  season: Season | null;
  weather: Sort | null;
}

const REFUSED_PULLS = new Set(["VALIDATION_ERROR", "NOT_ENOUGH_POINTS", "NOT_ENOUGH_TICKETS", "PULL_ID_TAKEN", "CHARACTER_REQUIRED"]);

export class World {
  readonly options = recallOptions();
  readonly keys = new Keys();
  readonly events = new Phaser.Events.EventEmitter();
  readonly boards: Record<string, Board>;
  readonly profile: Board;
  readonly guild: Guild;
  readonly link: Link;
  readonly crowd = new Set<Figure>();
  met: Look | null = null;
  look!: Look;
  points = 0;
  running = false;
  isLoaded = false;
  duplicatePercent: number | null = null;
  tickets = 0;
  pets: Pet[] = [];
  activePet: string | null = null;
  readonly guides = new Set<GuideKey>();
  private readonly finished = new Set<GuideKey>();
  private readonly owned = new Set<string>();
  ordering = false;
  private sip: ActiveDrink = { drink_key: null, until: null };
  private orders = 0;
  private settled = 0;
  private petted = 0;
  private unreported = false;
  private saving: Promise<void> | null = null;
  private mounting: Promise<void> | null = null;
  private readonly pulls = new Map<string, GachaPull>();

  constructor(
    readonly me: Me,
    private readonly leave: () => void,
    private readonly fixed: Fixed,
  ) {
    this.link = new Link(me.user_id);
    watchStudy(
      this.link,
      (words) => this.events.emit("say", words),
      (points) => this.settle(points),
    );
    this.link.events
      .on("entered", () => {
        this.isLoaded = false;
        this.report(this.unreported);
        this.recount().catch(() => {});
      })
      .on("resumed", () => this.report(this.unreported));
    const guild = (this.guild = createGuild(me.user_id));
    this.boards = {
      recruitment_board: new Board("팀원 모집 게시판", postList, guild),
      contest_board: new Board("공모전 게시판", contestList, guild),
      student_board: new Board("교육생 목록 게시판", studentList, guild),
    };
    this.profile = new Board("프로필", profilePage(me), guild);
  }

  get time(): TimeOfDay {
    return this.fixed.time ?? timeOfDay();
  }

  get season(): Season {
    return this.fixed.season ?? seasonOf(new Date());
  }

  get weather(): Weather | null {
    const { weather } = this.link;
    return this.fixed.weather ? { kind: this.fixed.weather, temperature: weather?.temperature ?? 0 } : weather;
  }

  get attire(): Attire {
    if (this.weather?.kind !== "snow") return this.season;
    return this.season === "winter" ? "winter_snow" : "snow";
  }

  profileOf(student: StudentDetail) {
    return new Board("프로필", studentDetail(student.user_id, { title: "프로필", known: student }), this.guild);
  }

  async load(closet: ClosetFile) {
    this.look ??= lookOf(closet, null);
    await this.mounting;
    await this.saving?.catch(() => {});
    await this.read(closet);
  }

  private async read(closet: ClosetFile) {
    const before = this.look;
    const [character] = await Promise.all([fetchCharacter(), this.recount()]);
    this.isLoaded = true;
    if (character) this.remind(character);
    const look = lookOf(closet, character);
    if (this.look !== before || sameLook(look, this.look)) return;
    this.look = look;
    this.events.emit("wear");
  }

  owns(slot: Goods, name: string) {
    return slot === "body" || this.owned.has(itemKey(slot, name));
  }

  async buy(slot: Goods, name: string) {
    const { item_key, points } = await buyItem(itemKey(slot, name));
    this.gain(item_key);
    this.settle(points);
  }

  private gain(key: string) {
    this.owned.add(key);
    const [slot, name] = key.split("/");
    if (slot !== "pet" || this.petOf(name)) return;
    this.petted++;
    this.pets = [...this.pets, { pet_key: name, nickname: null }];
  }

  petOf(name: string) {
    return this.pets.find(({ pet_key }) => pet_key === name);
  }

  walkPet(name: string | null) {
    return this.hold(this.changePets(async () => this.keepPets(await setActivePet(name))));
  }

  namePet(name: string, nickname: string | null) {
    return this.hold(
      this.changePets(async () => {
        const named = await renamePet(name, nickname);
        this.pets = this.pets.map((pet) => (pet.pet_key === named.pet_key ? named : pet));
      }),
    );
  }

  private async changePets(change: () => Promise<void>) {
    await this.saving?.catch(() => {});
    try {
      await change();
      this.petted++;
    } catch (error) {
      this.isLoaded = false;
      throw error;
    } finally {
      this.report();
    }
  }

  private keepPets({ items, active_pet_key }: MyPets) {
    this.pets = items;
    this.activePet = active_pet_key;
  }

  get drinking() {
    const { drink_key, until } = this.sip;
    const drink = DRINKS.find((one) => one.drink_key === drink_key);
    const left = until ? Date.parse(until) - this.link.now() : 0;
    return drink && until && left > 0 ? { drink, until, left } : null;
  }

  async drink({ drink_key }: Drink, replacesUntil: string | null) {
    this.ordering = true;
    try {
      const { points, active_drink } = await orderDrink(drink_key, replacesUntil);
      this.orders++;
      this.settle(points);
      this.sip = active_drink;
    } catch (error) {
      await this.recount().catch(() => {});
      throw error;
    } finally {
      this.ordering = false;
      this.report();
      this.events.emit("ordered");
    }
  }

  async loadGacha() {
    const { tickets, duplicate_percent } = await fetchGacha();
    this.tickets = tickets;
    this.duplicatePercent = duplicate_percent;
  }

  isPending(count: DrawCount, payment: Payment) {
    return this.pulls.has(`${payment}:${count}`);
  }

  async pull(count: DrawCount, payment: Payment) {
    const key = `${payment}:${count}`;
    const pull = this.pulls.get(key) ?? { id: crypto.randomUUID(), draw_count: count, paid_with: payment };
    this.pulls.set(key, pull);
    try {
      const { draws, points, tickets, duplicate_percent } = await pullGacha(pull);
      this.pulls.delete(key);
      for (const { item_key } of draws) this.gain(item_key);
      this.settle(points);
      this.tickets = tickets;
      this.duplicatePercent = duplicate_percent;
      return draws;
    } catch (error) {
      if (error instanceof ApiRequestError && REFUSED_PULLS.has(error.body.code)) this.pulls.delete(key);
      throw error;
    }
  }

  get isChanging() {
    return this.saving !== null || this.mounting !== null;
  }

  wear(look: Look) {
    return this.hold(this.save(look));
  }

  private hold(job: Promise<void>) {
    const saving = job.finally(() => {
      if (this.saving === saving) this.saving = null;
    });
    this.saving = saving;
    return saving;
  }

  private async save(look: Look) {
    try {
      await saveCharacter(outfitOf(look));
      this.dress(look);
    } catch (error) {
      this.isLoaded = false;
      throw error;
    } finally {
      this.report();
    }
  }

  toggleRide(closet: ClosetFile) {
    if (this.isChanging || this.link.wishedSeat) return;
    this.mounting = this.mount(closet, !this.look.riding).finally(() => (this.mounting = null));
  }

  private async mount(closet: ClosetFile, riding: boolean) {
    try {
      if (!this.isLoaded) await this.read(closet);
      if (this.link.wishedSeat || this.look.riding === riding) return;
      if (this.look.vehicle) await this.wear({ ...this.look, riding });
      else this.events.emit("say", "옷장에서 탈것을 먼저 골라 주세요.");
    } catch (error) {
      await this.read(closet).catch(() => {});
      if (this.look.riding !== riding) this.events.emit("say", describeError(error).message);
    }
  }

  get nickname() {
    return this.me.nickname ?? "";
  }

  get isNaming() {
    return !this.me.has_character || this.me.nickname === null;
  }

  async rename(wanted: string) {
    try {
      this.takeName(await changeNickname(wanted));
    } catch (error) {
      await fetchMe().then(({ data }) => this.takeName(data)).catch(() => {});
      if (this.me.nickname !== wanted) throw error;
    }
  }

  private takeName({ nickname, nickname_changes_left }: Pick<Me, "nickname" | "nickname_changes_left">) {
    const isNew = nickname !== this.me.nickname;
    Object.assign(this.me, { nickname, nickname_changes_left });
    if (!isNew) return;
    this.events.emit("renamed");
    this.report();
  }

  async finishOnboarding(answers: OnboardingInput, look: Look, nickname?: string) {
    const character = await completeOnboarding({ answers, character: { ...outfitOf(look), nickname } });
    if (nickname) this.me.nickname = nickname;
    this.remind(character);
    this.isLoaded = false;
    this.dress(look);
    await fetchItems().then((items) => {
      this.keep(items);
      this.isLoaded = true;
    }, () => {});
  }

  async finishGuide(key: GuideKey) {
    if (!this.guides.delete(key)) return;
    this.finished.add(key);
    await finishGuide(key).catch(() => {});
  }

  private remind({ pending_guides }: Character) {
    for (const key of pending_guides) if (!this.finished.has(key)) this.guides.add(key);
  }

  private report(changed = true) {
    if (!changed) return;
    this.unreported = this.link.state !== "joined";
    this.link.send("character_changed");
  }

  private async recount() {
    const { orders, settled, petted } = this;
    const [items, sip, pets] = await Promise.all([fetchItems(), fetchActiveDrink().catch(() => this.sip), fetchPets()]);
    this.keep(settled === this.settled ? items : { ...items, points: this.points });
    if (orders === this.orders) this.sip = sip;
    if (petted === this.petted) this.keepPets(pets);
  }

  private settle(points: number) {
    this.settled++;
    this.points = points;
  }

  private keep({ points, item_keys }: MyItems) {
    this.points = points;
    for (const key of item_keys) this.owned.add(key);
  }

  private dress(look: Look) {
    this.me.has_character = true;
    this.look = look;
    this.events.emit("wear");
  }

  choose<K extends OptionKey>(key: K, value: Options[K]) {
    if (this.options[key] === value) return true;
    this.options[key] = value;
    this.events.emit("option", key);
    return keepOptions(this.options);
  }

  get inUse() {
    return [...[...this.crowd].flatMap((figure) => figure.looks), ...(this.met ? [this.met] : [])];
  }

  async moveTo(channel: number) {
    await endStudy(this.link);
    await this.link.enter(channel);
  }

  async leaveChannel() {
    await endStudy(this.link);
    this.link.leave();
  }

  async logout() {
    await endStudy(this.link);
    this.leave();
  }
}
