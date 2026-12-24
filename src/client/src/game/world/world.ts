import * as Phaser from "phaser";
import type { ActiveEffects, Character, DrinkEffect, GachaPull, GuideKey, Me, MyItems, OnboardingInput } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { Board } from "../board/board";
import { contestList } from "../board/contests";
import { postList } from "../board/posts";
import { profilePage } from "../board/profile";
import { studentList } from "../board/students";
import { itemKey } from "../character/catalog";
import type { ClosetFile, Slot } from "../character/closet";
import type { Drink } from "../character/drinks";
import { lookOf, outfitOf, sameLook, type Look } from "../character/look";
import { createGuild } from "../data/guild";
import { buyItem, completeOnboarding, fetchCharacter, fetchEffects, fetchGacha, fetchItems, finishGuide, orderDrink, pullGacha, saveCharacter } from "../data/server";
import type { Figure } from "../character/figure";
import { Link } from "../net/link";
import { Keys } from "./keys";
import { keepOptions, recallOptions, type OptionKey, type Options } from "./options";
import { endStudy, watchStudy } from "./study";

export type DrawCount = GachaPull["draw_count"];
export type Payment = GachaPull["paid_with"];

const REFUSED_PULLS = new Set(["VALIDATION_ERROR", "NOT_ENOUGH_POINTS", "NOT_ENOUGH_TICKETS", "PULL_ID_TAKEN", "CHARACTER_REQUIRED"]);

export class World {
  readonly options = recallOptions();
  readonly keys = new Keys();
  readonly events = new Phaser.Events.EventEmitter();
  readonly boards: Record<string, Board>;
  readonly profile: Board;
  readonly link: Link;
  readonly crowd = new Set<Figure>();
  look!: Look;
  points = 0;
  running = false;
  isLoaded = false;
  duplicatePercent: number | null = null;
  tickets = 0;
  readonly guides = new Set<GuideKey>();
  private readonly finished = new Set<GuideKey>();
  private readonly owned = new Set<string>();
  private ends: Record<DrinkEffect, number> = { SPEED: 0, STUDY: 0 };
  private readonly pulls = new Map<string, GachaPull>();

  constructor(
    readonly me: Me,
    private readonly leave: () => void,
  ) {
    this.link = new Link(me.user_id);
    watchStudy(
      this.link,
      (words) => this.events.emit("say", words),
      (points) => (this.points = points),
    );
    const guild = createGuild(me.user_id);
    this.boards = {
      recruitment_board: new Board("팀원 모집 게시판", postList, guild),
      contest_board: new Board("공모전 게시판", contestList, guild),
      student_board: new Board("교육생 목록 게시판", studentList, guild),
    };
    this.profile = new Board("프로필", profilePage(me), guild);
  }

  async load(closet: ClosetFile) {
    this.look ??= lookOf(closet, null);
    const [character, items, effects] = await Promise.all([fetchCharacter(), fetchItems(), fetchEffects()]);
    this.keep(items);
    this.brew(effects);
    if (character) this.remind(character);
    const look = lookOf(closet, character);
    if (sameLook(look, this.look)) return;
    this.look = look;
    this.events.emit("wear");
  }

  owns(slot: Slot, name: string) {
    return slot === "body" || this.owned.has(itemKey(slot, name));
  }

  async buy(slot: Slot, name: string) {
    const { item_key, points } = await buyItem(itemKey(slot, name));
    this.owned.add(item_key);
    this.points = points;
  }

  get effects() {
    const now = this.link.now();
    return (["SPEED", "STUDY"] as const).map((effect) => ({ effect, left: this.ends[effect] - now })).filter(({ left }) => left > 0);
  }

  async drink({ drink_key, effects: given }: Drink) {
    const { points, effects } = await orderDrink(drink_key);
    this.points = points;
    this.brew(effects);
    if (given.includes("SPEED")) this.link.send("character_changed");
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
      for (const { item_key } of draws) this.owned.add(item_key);
      this.points = points;
      this.tickets = tickets;
      this.duplicatePercent = duplicate_percent;
      return draws;
    } catch (error) {
      if (error instanceof ApiRequestError && REFUSED_PULLS.has(error.body.code)) this.pulls.delete(key);
      throw error;
    }
  }

  async wear(look: Look) {
    await saveCharacter(outfitOf(look));
    this.dress(look);
    this.link.send("character_changed");
  }

  async finishOnboarding(answers: OnboardingInput, look: Look, nickname?: string) {
    const character = await completeOnboarding({ answers, character: { ...outfitOf(look), nickname } });
    if (nickname) this.me.nickname = nickname;
    this.remind(character);
    this.isLoaded = false;
    this.dress(look);
    await fetchItems().then((items) => this.keep(items), () => {});
  }

  async finishGuide(key: GuideKey) {
    if (!this.guides.delete(key)) return;
    this.finished.add(key);
    await finishGuide(key).catch(() => {});
  }

  private remind({ pending_guides }: Character) {
    for (const key of pending_guides) if (!this.finished.has(key)) this.guides.add(key);
  }

  private keep({ points, item_keys }: MyItems) {
    this.points = points;
    for (const key of item_keys) this.owned.add(key);
    this.isLoaded = true;
  }

  private brew({ speed_until, study_until }: ActiveEffects) {
    const at = (time: string | null) => (time ? Date.parse(time) : 0);
    this.ends = { SPEED: at(speed_until), STUDY: at(study_until) };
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
    return [...this.crowd].flatMap((figure) => figure.looks);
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
