import * as Phaser from "phaser";
import { realtime, sizes } from "../realtime";
import type { Player, WalkingPet } from "@shared/types/contracts";
import { closetFile, roomsFile, seasonsFile } from "../assets";
import { BOOSTS } from "../character/drinks";
import { Figure } from "../character/figure";
import { dropSheets, queueSheets } from "../character/sheets";
import type { HudScene } from "../hud/hud";
import type { LiveMap, Place } from "../net/link";
import { click } from "../sounds";
import { BLUE } from "../ui/theme";
import { Clock } from "./clock";
import { Crickets } from "./crickets";
import { sortByFloor } from "./depth";
import { Downfall, isFalling } from "./downfall";
import { TURN_MS, veer } from "./drive";
import { Engines, type Rider } from "./engines";
import { Fireflies } from "./fireflies";
import { foliageOf, type Foliage } from "./foliage";
import { Hooves } from "./hooves";
import { listen } from "./gestures";
import type { Action } from "./keys";
import { BEACONS, FACILITIES, nameOf } from "./names";
import { PetFigure } from "./pet";
import { Remote } from "./remote";
import { COMPASS, MAX_STEP_MS, bodyHalf, buildRoom, compass, footSpeed, isRest, project, ridden, rideSpeed, stride, type Box, type LaptopFrames, type Patch, type Placed, type Room, type Seat, type Spot, type Trip, type Walker } from "@shared/logic/room";
import { isNear, lightUp, pickTarget, type Usable } from "./rules";
import { Sky, type Glow } from "./sky";
import { bright } from "./tint";
import { entryOf, gather, signsUnder, type Member } from "./usables";
import { View } from "./view";
import { Views, type Pane } from "./views";
import { ECHO, Water, hasWater, isLive, type Fixed, type Mover } from "./water";
import type { World } from "./world";

const FADE = 160;
const DARK = [0x2e, 0x2e, 0x30] as const;
const WALK = realtime.move_speed_px_per_s;
const RUN = realtime.run_speed_px_per_s;
const WALL = 112;
const SORTED = 1000;
const FRONT = 5000;
const SHADE = { flat: 0.3, foot: 13, color: 0x21151a, alpha: 0.35 };
const RELEASE = 90;
const HEAD = 54;
const OPENING = 220;
const ROW = 0.2;
const TYPED = 450;
const VEIL = { alpha: 0.35, ease: 90, spots: [[0, 8], [0, 26], [0, 42], [-8, 26], [8, 26]] } as const;
const WAYS: Partial<Record<Action, [number, number]>> = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };

type Picture = Phaser.GameObjects.Image | Phaser.GameObjects.Sprite;

type Laptop = NonNullable<Seat["laptop"]>;

const framesOf = ({ kinds }: Laptop, kind?: string | null): LaptopFrames => kinds[kind ?? ""] ?? Object.values(kinds)[0];

interface Unit {
  title: string;
  things: Thing[];
  top: Spot;
  foot: Spot | null;
  seat: boolean;
  beacon: boolean;
  from: Spot;
  to: Spot;
}

export interface Thing extends Usable, Member {
  name: string;
  to: string | null;
  trip: Trip | null;
  unit: Unit | null;
  facility: string | null;
  image: Picture;
  leaves: Phaser.GameObjects.Image | null;
  outline: Phaser.GameObjects.Image | null;
  glow: Glow | null;
  crown: number;
  span: Box | null;
  veil: boolean;
  host: Thing | null;
  riders: Thing[];
  depth: number;
  seats: Seat[];
}

interface Perch {
  chair: Thing;
  seat: Seat;
}

interface Seated extends Perch {
  desk: Thing;
  laptop: Phaser.GameObjects.Image | null;
  clock: number;
}

interface Person {
  thing: Thing | null;
  figure: Figure | PetFigure | null;
  box: Box;
}

export class HallScene extends Phaser.Scene {
  private room!: Room;
  private figure!: Figure;
  private view!: View;
  private hud!: HudScene;
  private bodies!: Phaser.GameObjects.Graphics;
  private things: Thing[] = [];
  private furniture: Thing[] = [];
  private units: Unit[] = [];
  private usables: Thing[] = [];
  private veils: Thing[] = [];
  private water: Water | null = null;
  private sky!: Sky;
  private panes: Pane[] = [];
  private views!: Views;
  private fireflies: Fireflies | null = null;
  private downfall: Downfall | null = null;
  private foliage!: Foliage;
  private crickets!: Crickets;
  private readonly held = new Map<string, [number, number]>();
  private dragging = false;
  private grabbing = false;
  private walking = false;
  private target: Thing | null = null;
  private seated: Seated | null = null;
  private readonly remotes = new Map<string, Remote>();
  private readonly sitters = new Map<string, Seated>();
  private readonly pets = new Map<string, PetFigure>();
  private readonly clock = new Clock();
  private chairs = new Map<string, Perch>();
  private bound: LiveMap | null = null;
  private unbind = () => {};
  private sent = "";
  private sentAt = 0;
  private epoch = -1;
  private trip!: Trip;
  private zoom?: number | null;
  private leaving = false;
  private traveling = false;
  private facing = "N";
  private turning = 0;
  private course = "";
  private coasting = false;
  private turnIn = 0;
  private cursor = "";
  private at!: Walker;
  private riding = false;
  private vehicle: string | null = null;
  private engines!: Engines;
  private hooves!: Hooves;
  private pace = WALK;
  private release = () => {};
  private readonly onPlayer = () => this.figure.spot;

  constructor(private readonly world: World) {
    super("hall");
  }

  init({ trip, zoom }: { trip: Trip; zoom?: number | null }) {
    this.trip = trip;
    this.zoom = zoom;
    this.leaving = false;
    this.traveling = false;
    this.things = [];
    this.furniture = [];
    this.units = [];
    this.usables = [];
    this.veils = [];
    this.water = null;
    this.fireflies = null;
    this.downfall = null;
    this.panes = [];
    this.target = null;
    this.seated = null;
    this.remotes.clear();
    this.sitters.clear();
    this.pets.clear();
    this.world.crowd.clear();
    this.bound = null;
    this.sent = "";
    this.epoch = -1;
    this.dragging = this.grabbing = this.walking = false;
    this.facing = this.trip.facing;
    this.riding = false;
    this.course = "";
    this.coasting = false;
    this.turnIn = 0;
    this.cursor = "";
    this.held.clear();
  }

  preload() {
    queueSheets(this, closetFile(this), this.world.look);
  }

  create() {
    const closet = closetFile(this);
    this.hud = this.scene.get("hud") as HudScene;
    const { room, x, y } = this.trip;
    this.room = buildRoom(roomsFile(this), room);
    this.engines = new Engines(this, this.world.options, closet);
    this.hooves = new Hooves(this, this.world.options, closet);
    this.crickets = new Crickets(this, this.world.options);
    this.at = { x, y, half: closet.shape.half };
    this.placeRoom();
    this.figure = this.newFigure();
    this.figure.dress(this.world.look);
    this.figure.stand(project(x, y), "idle_" + this.facing, 0);
    this.order();
    this.bodies = this.add.graphics().setDepth(FRONT * 2);
    this.drawBodies();

    const { cols, rows } = this.room;
    this.cameras.main.fadeIn(FADE, ...DARK);
    this.view = new View(this.cameras.main, { left: -rows * 32, right: cols * 32, top: -WALL, bottom: (cols + rows) * 16 }, this.onPlayer, this.zoom);
    this.release = listen(this, {
      hold: () => {
        this.grabbing = this.view.held = true;
        if (!this.view.focus) this.view.release();
      },
      drag: (dx, dy) => {
        this.dragging = this.grabbing;
        this.view.drag(dx, dy);
      },
      drop: (speed) => {
        if (this.dragging && !this.view.focus) this.view.fling(speed);
        this.grabbing = this.dragging = this.view.held = false;
      },
      pinch: (factor, now, before) => {
        this.dragging = true;
        this.view.zoomBy(factor, now, before);
      },
      wheel: (factor, p) => this.view.zoomBy(factor, this.walking ? null : p),
      tap: (p) => this.click(p),
    });

    const change = () => this.drawBodies();
    const wear = () => void this.wear();
    const blur = () => {
      this.held.clear();
      this.stop();
    };
    const hush = () => {
      this.engines.stop();
      this.crickets.stop();
    };
    const sync = () => this.sync();
    const settled = () => (this.traveling = false);
    const resumed = () => {
      this.traveling = false;
      this.sent = "";
    };
    const quit = () => {
      this.leaving = true;
      this.unbind();
    };
    const { link } = this.world;
    this.world.events.on("option", change).on("wear", wear);
    link.events.on("patch", sync).on("travel_failed", settled).on("resumed", resumed).on("entered", quit);
    this.game.events.on(Phaser.Core.Events.BLUR, blur).on(Phaser.Core.Events.HIDDEN, blur).on(Phaser.Core.Events.HIDDEN, hush);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.world.events.off("option", change).off("wear", wear);
      link.events.off("patch", sync).off("travel_failed", settled).off("resumed", resumed).off("entered", quit);
      this.unbind();
      this.game.events.off(Phaser.Core.Events.BLUR, blur).off(Phaser.Core.Events.HIDDEN, blur).off(Phaser.Core.Events.HIDDEN, hush);
      hush();
      for (const remote of this.remotes.values()) remote.overhead.destroy();
      for (const { tag } of this.pets.values()) tag.destroy();
    });
    this.sync();
    this.sweep();
  }

  press(action: Action, { code, repeat }: KeyboardEvent) {
    if (this.leaving || this.traveling) return;
    const way = WAYS[action];
    if (way && !(repeat && this.isSitting)) this.held.set(code, way);
    if (action !== "use" || repeat) return;
    if (this.isSitting) this.rise();
    else if (this.target) this.use(this.target);
  }

  lift(code: string) {
    this.held.delete(code);
  }

  rest() {
    this.held.clear();
  }

  get roomKey() {
    return this.trip.room;
  }

  get roomName() {
    return this.room.name;
  }

  get magnification() {
    return this.view?.scale;
  }

  get since() {
    return this.seated ? this.startedAt(this.seated.seat.id) : null;
  }

  say(userId: string, words: string) {
    this.remotes.get(userId)?.overhead.say(words);
  }

  update(_: number, ms: number) {
    this.release();
    this.adopt();
    this.mount();
    const [x, y] = this.hud.isBusy || this.leaving || this.traveling ? [0, 0] : this.heading();
    const before = this.walking;
    const from = this.at;
    if (x || y) this.rise();
    const [way, speed] = this.riding ? this.drive(x, y, ms) : this.walk(x, y, ms);
    const to = way ? stride(this.room, this.at, ...COMPASS[way], speed, ms) : this.at;
    this.walking = Math.hypot(to.x - this.at.x, to.y - this.at.y) > 0.01;
    this.at = to;
    this.report(from, this.walking && way ? way : this.facing, ms);
    if (this.seated) this.settle(this.seated, this.figure, ms, this.world.look.laptop);
    else this.figure.stand(project(this.at.x, this.at.y), (this.walking ? "walk_" : "idle_") + this.facing, this.riding ? ms : (ms * speed) / WALK);
    const now = this.clock.tick(this.world.link.now(), ms);
    this.others(now, ms);
    for (const [userId, pet] of this.pets) {
      const owner = this.figureOf(userId);
      if (pet.isCarried && owner) pet.ride(owner.crown, ms);
      else pet.walk(now, ms, owner === this.figure ? project(this.at.x, this.at.y) : undefined);
    }
    const isSilent = this.leaving || this.world.link.state !== "joined" || this.scene.isActive("scout");
    const riders = isSilent ? [] : this.riders();
    this.engines.update(riders, ms);
    this.hooves.update(riders);
    this.order();
    if (this.walking && !before) this.view.lookAt(this.onPlayer);
    this.view.update(ms);
    this.water?.update(this.cameras.main, this.movers(), this.time.now);
    this.sky.update(this.cameras.main, ms);
    const { attire, season, weather } = this.world;
    const bugs = season === "winter" || isFalling(weather?.kind) ? 0 : this.sky.night;
    this.fireflies?.update(this.cameras.main, bugs, this.time.now);
    this.crickets.update(this.leaving || this.scene.isActive("scout") ? 0 : bugs);
    this.downfall?.update(this.cameras.main, weather?.kind, ms);
    this.foliage.wear(attire, false);
    this.foliage.update(ms);
    this.unveil(ms);
    this.views.update(this.sky.time, ms);
    this.hud.follow(this.over(this.figure, this.pets.get(this.world.me.user_id)));
    for (const [userId, remote] of this.remotes) remote.overhead.follow(this.over(remote.figure, this.pets.get(userId)));
    for (const pet of this.pets.values()) pet.tag.follow(this.view.toScreen(pet.top));
    if (this.leaving) this.glow(null);
    else this.light();
  }

  private mount() {
    const me = this.mapState()?.players.get(this.world.me.user_id);
    const vehicle = ridden(me ? me.outfit : this.world.look);
    const half = bodyHalf(vehicle, sizes(closetFile(this).shape.half));
    this.pace = rideSpeed(vehicle, realtime.ride_speeds_px_per_s, WALK);
    this.vehicle = vehicle;
    if (!!vehicle === this.riding && half === this.at.half) return;
    this.riding = !!vehicle;
    this.at = { ...this.at, half };
    this.drawBodies();
  }

  private async wear() {
    const { look } = this.world;
    await this.figure.wear(look);
    if (look === this.world.look && !this.hud.isBusy) this.sweep();
  }

  private sweep() {
    if (this.scene.isActive("window")) return;
    dropSheets(this, closetFile(this), [this.world.look, ...this.world.inUse]);
  }

  private newFigure() {
    const figure = new Figure(this, closetFile(this), this.floor);
    this.world.crowd.add(figure);
    return figure;
  }

  private get floor() {
    return this.room.layers.map(({ name }) => name.startsWith("floor")).lastIndexOf(true) + 0.5;
  }

  private figureOf(userId: string) {
    return userId === this.world.me.user_id ? this.figure : this.remotes.get(userId)?.figure;
  }

  private over({ spot, rise }: Figure, pet?: PetFigure) {
    if (pet?.isCarried) {
      const { x, y } = this.view.toScreen(pet.top);
      return { x, y: y - pet.tag.height };
    }
    return this.view.toScreen({ x: spot.x, y: spot.y - HEAD - rise });
  }

  private mapState() {
    return this.world.link.map(this.trip.room);
  }

  private mySeat() {
    let found: string | null = null;
    this.mapState()?.seats.forEach((seat, id) => {
      if (seat.user_id === this.world.me.user_id) found = id;
    });
    return found as string | null;
  }

  private startedAt(seatId: string) {
    const seat = this.mapState()?.seats.get(seatId);
    return seat?.started_at ? this.world.link.localTime(seat.started_at) : null;
  }

  private sync() {
    if (this.leaving) return;
    const { place } = this.world.link;
    if (place && place.mapKey !== this.trip.room) return this.arrive(place);
    const map = this.mapState();
    if (map && map !== this.bound) this.bind(map);
  }

  private bind(map: LiveMap) {
    this.unbind();
    for (const userId of [...this.remotes.keys()]) this.part(userId);
    for (const userId of [...this.sitters.keys()]) this.stopSitting(userId);
    for (const userId of [...this.pets.keys()]) this.unleash(userId);
    this.bound = map;
    this.unbind = this.world.link.watchMap(map, {
      join: (player, userId) => this.join(player, userId),
      change: (player, userId) => {
        const remote = this.remotes.get(userId);
        if (remote) this.show(remote, player);
      },
      part: (userId) => {
        this.part(userId);
        this.sweep();
      },
      take: (userId, seatId) => this.take(userId, seatId),
      free: (userId, seatId) => this.free(userId, seatId),
      lead: (pet, userId) => this.lead(pet, userId),
      unleash: (userId) => this.unleash(userId),
    });
    if (this.seated && map.seats.get(this.seated.seat.id)?.user_id !== this.world.me.user_id) this.getUp();
    this.sweep();
  }

  private join(player: Player, userId: string) {
    if (userId === this.world.me.user_id) return;
    const remote = new Remote(
      this.newFigure(),
      this.hud.stranger(player.nickname, () => {
        const taken = this.sitters.get(userId);
        return taken ? this.startedAt(taken.seat.id) : null;
      }),
      this.room,
      closetFile(this).shape.half,
    );
    this.remotes.set(userId, remote);
    this.show(remote, player);
  }

  private show(remote: Remote, player: Player) {
    remote.overhead.rename(player.nickname);
    void remote.dress(closetFile(this), player)?.then(() => {
      if (this.scene.isActive()) this.sweep();
    });
    remote.sample(player);
  }

  private part(userId: string) {
    const remote = this.remotes.get(userId);
    if (!remote) return;
    this.world.crowd.delete(remote.figure);
    remote.destroy();
    this.remotes.delete(userId);
  }

  private lead(pet: WalkingPet, userId: string) {
    let figure = this.pets.get(userId);
    if (!figure) this.pets.set(userId, (figure = new PetFigure(this, closetFile(this), this.floor, this.hud.nameTag())));
    figure.sample(pet);
  }

  private unleash(userId: string) {
    this.pets.get(userId)?.destroy();
    this.pets.delete(userId);
  }

  private take(userId: string, seatId: string) {
    if (userId === this.world.me.user_id) {
      const perch = this.chairs.get(seatId);
      if (!perch || this.world.link.wishedSeat !== seatId) return;
      const isNew = this.seated?.seat.id !== seatId;
      this.getUp();
      this.seated = this.sitDown(perch, this.world.look.laptop);
      if (isNew) click(this);
      return;
    }
    const perch = this.chairs.get(seatId);
    if (!perch) return;
    this.stopSitting(userId);
    const made = this.sitDown(perch, this.remotes.get(userId)?.look?.laptop);
    if (!this.remotes.has(userId) && perch.seat.laptop) made.clock = framesOf(perch.seat.laptop).opening.length * OPENING;
    this.sitters.set(userId, made);
  }

  private free(userId: string, seatId: string) {
    if (userId === this.world.me.user_id) {
      if (this.seated?.seat.id === seatId) this.getUp();
    } else if (this.sitters.get(userId)?.seat.id === seatId) {
      this.stopSitting(userId);
    }
  }

  private others(now: number, ms: number) {
    for (const [userId, remote] of this.remotes) {
      const seated = this.sitters.get(userId);
      if (seated) {
        this.settle(seated, remote.figure, ms, remote.look?.laptop);
        continue;
      }
      const { x, y, direction, moving, run } = remote.view(now);
      remote.figure.stand(project(x, y), (moving ? "walk_" : "idle_") + direction, moving && !remote.isRiding ? (ms * remote.onFootSpeed(run, now)) / WALK : ms);
    }
  }

  private riders(): Rider[] {
    const others = [...this.remotes].filter(([id]) => !this.sitters.has(id));
    return [
      ...(this.seated ? [] : [{ id: this.world.me.user_id, vehicle: this.vehicle, far: 0, moving: this.walking, hoof: this.figure.hoof }]),
      ...others.map(([id, { vehicle, at, isMoving, figure }]) => ({ id, vehicle, far: Math.hypot(at.x - this.at.x, at.y - this.at.y), moving: isMoving, hoof: figure.hoof })),
    ];
  }

  private adopt() {
    const player = this.mapState()?.players.get(this.world.me.user_id);
    if (!player || player.epoch === this.epoch) return;
    this.epoch = player.epoch;
    this.at = { ...this.at, x: player.x, y: player.y };
    this.sent = "";
  }

  private report(from: Spot, heading: string, ms: number) {
    const moving = this.walking;
    const run = moving && this.world.running && !this.riding;
    const state = `${moving},${heading},${run},${this.facing}`;
    const now = performance.now();
    if (state === this.sent && !(moving && now - this.sentAt >= realtime.report_repeat_ms)) return;
    this.sent = state;
    this.sentAt = now;
    this.tell(from, heading, moving, run, Math.min(ms, MAX_STEP_MS));
  }

  private stop() {
    this.sent = `false,${this.facing},false,${this.facing}`;
    this.tell(this.at, this.facing, false, false, 0);
  }

  private tell({ x, y }: Spot, heading: string, moving: boolean, run: boolean, ago: number) {
    const { link } = this.world;
    if (this.epoch < 0) return;
    link.send("move_report", { epoch: this.epoch, x, y, direction: this.facing, heading, moving, run, sent_at: link.now() - ago });
  }

  private arrive({ mapKey, player }: Place) {
    const trip = { room: mapKey, x: player.x, y: player.y, facing: player.direction };
    this.leaving = true;
    this.unbind();
    this.hud.label([], []);
    const camera = this.cameras.main;
    camera.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () => this.scene.restart({ trip, zoom: this.view.scale }));
    camera.fadeOut(FADE, ...DARK);
  }

  private place({ key, piece, flip, x, y, boxes, span, facility, to, trip, seats }: Placed, layer?: Phaser.GameObjects.Layer): Thing {
    const spot = project(x, y);
    const left = Math.floor(spot.x - piece.w / 2);
    const top = Math.floor(spot.y - (piece.centered ? piece.h / 2 : piece.h));
    const add = (frame: string) => this.add.image(left, top, "hall", frame).setOrigin(0).setFlipX(flip);
    const image = piece.frames ? this.animate(key, piece.frames, left, top).setFlipX(flip) : add(piece.rim ?? key).setName(piece.leaves ? "" : key);
    const entry = piece.outline ? entryOf(piece.name) : null;
    const outline = piece.outline && entry !== null ? add(piece.outline).setVisible(false).setTint(BLUE).setBlendMode(bright(this)) : null;
    const patch = ([frame, x, y]: Patch) => {
      const part = add(frame);
      return part.setPosition(left + (flip ? piece.w - x - part.width : x), top + y);
    };
    const leaves = piece.leaves ? patch(piece.leaves) : null;
    if (piece.shadow) for (const part of [image, leaves]) if (part) this.flatten(part, top + piece.h - SHADE.foot);
    const lit = piece.lit ? patch(piece.lit).setVisible(false) : null;
    const views = Object.entries(piece.views ?? {}).map(([time, view]) => [time, patch(view).setVisible(false)] as const);
    if (views.length) this.panes.push({ picture: image, views: Object.fromEntries(views) });
    const glow = lit || piece.light ? { image: lit, light: piece.light ?? null, foot: spot } : null;
    layer?.add([image, leaves, outline, lit, ...views.map(([, view]) => view)].filter((each) => each !== null));
    const thing: Thing = { name: piece.name, facility, to, trip, image, leaves, outline, glow, crown: piece.crown, box: boxes[0] ?? null, span, veil: piece.veil ?? false, near: piece.near ?? 0, host: null, riders: [], depth: NaN, entry, unit: null, seats };
    if (piece.outline) this.things.push(thing);
    if (thing.veil) this.veils.push(thing);
    return thing;
  }

  private flatten({ x, y, flipX, frame }: Picture, foot: number) {
    if (!isLive(this)) return;
    const { flat, color, alpha } = SHADE;
    this.add.image(x, foot - (foot - y) * flat, "hall", frame.name).setOrigin(0).setFlipX(flipX).setScale(1, flat).setTintFill(color).setAlpha(alpha).setDepth(this.floor);
  }

  private animate(key: string, frames: [string, number][], left: number, top: number) {
    if (!this.anims.exists(key)) {
      this.anims.create({ key, frames: frames.map(([frame, duration]) => ({ key: "hall", frame, duration })), repeat: -1 });
    }
    return this.add.sprite(left, top, "hall", key).setOrigin(0).play(key);
  }

  private placeRoom() {
    this.foliage = foliageOf(this.textures.get("hall"), seasonsFile(this));
    this.foliage.wear(this.world.attire, true);
    const { layers } = this.room;
    const wet = hasWater(this.room);
    const mirrored: Fixed[] = [];
    const pads: Picture[] = [];
    const sunken: Picture[] = [];
    const firstSorted = layers.findIndex(({ sorted }) => sorted);
    layers.forEach((layer, n) => {
      if (layer.sorted || (layer.name === "water" && isLive(this))) return;
      if (layer.name === "sunken") {
        sunken.push(...layer.things.map((placed) => this.place(placed).image));
        return;
      }
      const base = (firstSorted < 0 || n < firstSorted ? 0 : FRONT) + n;
      const sheet = this.add.layer().setDepth(base);
      const afloat = layer.name === "water_deco";
      layer.things.forEach((placed, i) => {
        const thing = this.place(placed, sheet);
        this.raise(thing, base + i * 1e-3);
        if (wet && placed.piece.span) mirrored.push({ image: thing.image, span: placed.span!, afloat, depth: afloat ? ECHO.front : ECHO.back });
        else if (afloat) pads.push(thing.image);
      });
    });
    const sorted = layers.filter((layer) => layer.sorted).flatMap(({ things }) => things);
    this.furniture = sorted.filter(({ span }) => span).map((thing) => this.place(thing));
    const order = this.sorted(this.furniture);
    const loose = sorted.filter(({ span }) => !span).sort((a, b) => a.x + a.y - b.x - b.y);
    for (const placed of loose) {
      const thing = this.place(placed);
      const foot = project(placed.x, placed.y);
      const host = order.filter(({ image }) => this.isSolid(image, foot.x, foot.y - 2)).pop() ?? null;
      thing.host = host;
      thing.box = host ? host.box : [placed.x - 1, placed.y - 1, placed.x, placed.y];
      thing.span = host ? host.span : thing.box;
      if (host) {
        thing.near = host.near;
        host.riders.push(thing);
      } else {
        this.furniture.push(thing);
      }
    }
    if (wet) {
      this.sorted(this.furniture).forEach((thing, i) => this.raise(thing, SORTED + i));
      for (const { image, leaves, span } of this.furniture) {
        for (const part of [image, leaves]) if (part) mirrored.push({ image: part, span: span!, afloat: false, depth: null });
      }
      this.water = new Water(this, this.room, this.trip.room, 0.5, mirrored, pads, sunken);
    }
    this.sky = new Sky(this, this.room.outdoor, () => this.world.time, this.furniture.flatMap(({ glow }) => glow ?? []));
    this.views = new Views(this, this.panes, this.sky.time);
    if (this.room.outdoor) {
      this.fireflies = new Fireflies(this, this.room, FRONT - 1, ECHO.above);
      this.downfall = new Downfall(this, FRONT - 1, this.world.weather?.kind);
    }
    this.units = gather(this.things).map((things) => this.unite(things));
    this.usables = this.units.flatMap(({ things }) => things);
    this.chairs = new Map(this.things.flatMap((chair) => chair.seats.map((seat) => [seat.id, { chair, seat }] as const)));
  }

  private movers(): Mover[] {
    const figures = [this.figure, ...[...this.remotes.values()].map(({ figure }) => figure)];
    const pets = [...this.pets].map(([userId, pet]) => ({ images: pet.pictures, foot: (pet.isCarried ? this.figureOf(userId)?.spot : null) ?? pet.spot }));
    return [...figures.map(({ pictures, spot }) => ({ images: pictures, foot: spot })), ...pets];
  }

  private unveil(ms: number) {
    const { spot, rise, depth } = this.figure;
    const ease = Math.exp(-ms / VEIL.ease);
    for (const { image, leaves, depth: at } of this.veils) {
      const parts = leaves ? [image, leaves] : [image];
      const hides = at > depth && VEIL.spots.some(([x, y]) => parts.some((part) => this.isSolid(part, spot.x + x, spot.y - y - rise)));
      const goal = hides ? VEIL.alpha : 1;
      if (image.alpha === goal) continue;
      const alpha = Math.abs(image.alpha - goal) < 0.01 ? goal : goal + (image.alpha - goal) * ease;
      for (const part of parts) part.setAlpha(alpha);
    }
  }

  private unite(things: Thing[]) {
    const left = Math.min(...things.map(({ image }) => image.x));
    const right = Math.max(...things.map(({ image }) => image.x + image.width));
    const tops = things.map(({ image, crown }) => {
      const middle = image.x + image.width / 2;
      for (let y = image.y + crown; y < image.y + image.height; y++) if (this.isSolid(image, middle, y)) return y;
      return image.y + crown;
    });
    const bottom = Math.max(...things.map(({ image }) => image.y + image.height));
    const centre = (left + right) / 2;
    const under = things.some(({ entry }) => signsUnder(entry));
    const unit: Unit = {
      title: this.titleOf(things.find(({ facility, to }) => facility || to) ?? things[0]),
      things,
      top: { x: centre, y: Math.min(...tops) },
      foot: under ? { x: centre, y: bottom } : null,
      seat: things.some(({ seats }) => seats.length > 0),
      beacon: things.some(({ facility }) => facility !== null && BEACONS.has(facility)),
      from: { x: left, y: Math.min(...things.map(({ image }) => image.y)) },
      to: { x: right, y: bottom },
    };
    for (const thing of things) thing.unit = unit;
    return unit;
  }

  private sorted(things: Thing[]) {
    return sortByFloor(things.map((thing) => ({ thing, box: thing.span! }))).map(({ thing }) => thing);
  }

  private raise(thing: Thing, depth: number) {
    if (thing.depth === depth) return;
    thing.depth = depth;
    thing.image.setDepth(depth);
    thing.leaves?.setDepth(depth);
    thing.outline?.setDepth(depth + 1e-4);
    thing.glow?.image?.setDepth(depth + 2e-4);
    thing.riders.forEach((rider, i) => this.raise(rider, depth + (i + 1) * 1e-2));
  }

  private order() {
    const person = (figure: Figure, { x, y }: Spot, half: number): Person => ({ thing: null, figure, box: [x - half, y - half, x + half, y + half] });
    const people = this.seated ? [] : [person(this.figure, this.at, this.at.half)];
    for (const [userId, remote] of this.remotes) {
      if (!this.sitters.has(userId)) people.push(person(remote.figure, remote.at, remote.half));
    }
    for (const pet of this.pets.values()) if (!pet.isCarried) people.push({ thing: null, figure: pet, box: pet.box });
    const furniture = this.furniture.map((thing): Person => ({ thing, figure: null, box: thing.span! }));
    sortByFloor([...furniture, ...people]).forEach(({ thing, figure }, i) => {
      if (thing) this.raise(thing, SORTED + i);
      else figure!.lift(SORTED + i);
    });
    if (this.seated) this.lean(this.seated, this.figure);
    for (const [userId, seated] of this.sitters) {
      const remote = this.remotes.get(userId);
      if (remote) this.lean(seated, remote.figure);
    }
    for (const [userId, pet] of this.pets) if (pet.isCarried) pet.lift(this.figureOf(userId)?.crown.depth ?? SORTED);
  }

  private lean({ chair, seat, desk, laptop }: Seated, figure: Figure) {
    const ahead = chair.seats.filter((other) => other.x + other.y < seat.x + seat.y).length;
    figure.lift(chair.depth + (seat.facing.startsWith("S") ? 0.5 : -0.5) + ahead * ROW);
    laptop?.setDepth(desk.depth + 0.25);
  }

  private settle(seated: Seated, figure: Figure, ms: number, kind?: string | null) {
    const { facing, x, y, laptop } = seated.seat;
    if (!laptop || !seated.laptop) return figure.stand(project(x, y), "sit_" + facing, 0);
    const { opening, typing } = framesOf(laptop, kind);
    const typed = seated.clock - opening.length * OPENING;
    seated.laptop.setFrame(typed < 0 ? opening[Math.floor(seated.clock / OPENING)] : typing[Math.floor(typed / TYPED) % typing.length]);
    seated.clock += ms;
    figure.stand(project(x, y), "sit_" + facing, typed < 0 ? 0 : ms);
  }

  private sitDown({ chair, seat }: Perch, kind?: string | null): Seated {
    if (!seat.laptop) return { chair, seat, desk: chair, laptop: null, clock: 0 };
    const { x, y } = seat.laptop;
    const { opening } = framesOf(seat.laptop, kind);
    const top = project(x, y);
    const desk = this.sorted(this.furniture).filter((thing) => !thing.seats.length && this.isSolid(thing.image, top.x, top.y - 2)).pop() ?? chair;
    const laptop = this.add.image(Math.round(top.x), Math.floor(top.y), "hall", opening[0]).setOrigin(0.5, 1).setFlipX(chair.image.flipX);
    return { chair, seat, desk, laptop, clock: 0 };
  }

  private stopSitting(userId: string) {
    this.sitters.get(userId)?.laptop?.destroy();
    this.sitters.delete(userId);
  }

  private get isSitting() {
    return this.world.link.wishedSeat !== null;
  }

  private getUp() {
    this.seated?.laptop?.destroy();
    this.seated = null;
  }

  private rise() {
    if (!this.isSitting) return;
    if (this.seated) click(this);
    this.getUp();
    this.world.link.rise();
  }

  private ask(chair: Thing) {
    if (this.isSitting || this.mySeat()) return;
    const taken = this.mapState()?.seats;
    const far = ({ x, y }: Seat) => Math.hypot(x - this.at.x, y - this.at.y);
    const open = chair.seats.filter(({ id }) => !taken?.get(id));
    const seat = (open.length ? open : chair.seats).reduce((a, b) => (far(b) < far(a) ? b : a));
    this.stop();
    this.world.link.sit(seat.id, isRest(seat));
  }

  private isSolid(image: Picture, x: number, y: number) {
    const u = Math.floor(x) - image.x;
    const v = Math.floor(y) - image.y;
    if (u < 0 || v < 0 || u >= image.width || v >= image.height) return false;
    return this.textures.getPixelAlpha(image.flipX ? image.width - 1 - u : u, v, "hall", image.name || image.frame.name) > 0;
  }

  private pick(point: Spot) {
    const { x, y } = this.view.toWorld(point);
    let top: Thing | null = null;
    for (const thing of this.things) if ((!top || thing.depth > top.depth) && this.isSolid(thing.image, x, y)) top = thing;
    return top;
  }

  private aim(point: Spot) {
    const top = this.pick(point);
    if (top?.unit) return top;
    return top?.host?.unit ? top.host : null;
  }

  private meet(point: Spot, thing: Thing | null) {
    const spot = this.view.toWorld(point);
    let met: { userId: string; depth: number } | null = null;
    for (const [userId, { figure }] of this.remotes) {
      if (figure.depth > (met?.depth ?? -Infinity) && figure.covers(spot)) met = { userId, depth: figure.depth };
    }
    if (!met || (thing && !thing.seats.length && thing.depth > met.depth)) return null;
    return met.userId;
  }

  private greet(userId: string) {
    const look = this.remotes.get(userId)?.look;
    const player = this.mapState()?.players.get(userId);
    if (!look || !player) return;
    click(this);
    this.hud.meet({ userId, nickname: player.nickname, look });
  }

  private click(point: Spot) {
    if (this.leaving || this.traveling) return;
    const thing = this.aim(point);
    const userId = this.meet(point, thing);
    if (userId) this.greet(userId);
    else if (thing && !thing.seats.length) this.use(thing);
  }

  private use(thing: Thing) {
    this.held.clear();
    if (thing.seats.length) {
      if (isNear(this.at, thing)) this.ask(thing);
    } else if (thing.trip) {
      this.travel(thing.trip);
    } else {
      click(this);
      this.hud.use(thing.facility, this.titleOf(thing));
    }
  }

  private travel({ room }: Trip) {
    if (!this.seated) click(this);
    this.rise();
    this.traveling = true;
    this.world.link.send("map_travel", { map_key: room });
  }

  private titleOf({ facility, to, name }: Thing) {
    return to || (facility && FACILITIES[facility]) || nameOf(name);
  }

  private heading() {
    let x = 0;
    let y = 0;
    for (const way of this.held.values()) {
      x += way[0];
      y += way[1];
    }
    return [Math.sign(x), Math.sign(y)];
  }

  private walk(x: number, y: number, ms: number): [string | null, number] {
    const me = this.mapState()?.players.get(this.world.me.user_id);
    const speed = footSpeed(this.world.running ? RUN : WALK, me, this.world.link.now(), BOOSTS);
    if (!x && !y) {
      this.turning = 0;
      return [null, speed];
    }
    const way = compass(x, y);
    this.turn(way, ms);
    return [way, speed];
  }

  private drive(x: number, y: number, ms: number): [string | null, number] {
    this.turning = 0;
    const way = x || y ? compass(x, y) : "";
    if (way !== this.course) {
      this.coasting = !!way && this.facing === this.course && this.isReleasing(way);
      if (this.coasting) this.turnIn = TURN_MS;
      this.course = way;
    }
    if (way && way !== this.facing && this.turnIn <= 0) {
      this.facing = veer(this.facing, way);
      this.turnIn += TURN_MS;
      this.coasting = false;
    }
    this.turnIn -= Math.min(ms, MAX_STEP_MS);
    if (!way || way === this.facing) this.turnIn = Math.max(0, this.turnIn);
    return [way === this.facing || this.coasting ? this.facing : null, this.pace];
  }

  private isReleasing(next: string) {
    return next.length < this.facing.length && this.facing.includes(next);
  }

  private turn(next: string, ms: number) {
    const releasing = this.isReleasing(next);
    this.turning = releasing ? this.turning + ms : 0;
    if (releasing && this.turning < RELEASE) return;
    this.facing = next;
    this.turning = 0;
  }

  private glow(met: string | null) {
    for (const [userId, { figure }] of this.remotes) figure.glow(userId === met);
  }

  private light() {
    const [x, y] = COMPASS[this.facing];
    const size = Math.hypot(x + y, y - x);
    const { activePointer: mouse, manager } = this.input;
    const aimed = mouse.event && !mouse.wasTouch && manager.isOver && !this.dragging && !this.hud.isBusy && !this.hud.covers(mouse);
    const under = aimed ? this.aim(mouse) : null;
    const met = aimed ? this.meet(mouse, under) : null;
    const hovered = met ? null : under;
    this.glow(met);
    const lit = this.seated ? new Set(hovered ? [hovered] : []) : lightUp(this.usables, this.at, hovered);
    for (const { things } of this.units) {
      const on = things.some((thing) => lit.has(thing));
      for (const thing of things) {
        if (on) lit.add(thing);
        thing.outline!.setVisible(on);
      }
    }
    const ahead = { x: (x + y) / size, y: (y - x) / size };
    this.target = this.seated ? null : pickTarget(lit, this.at, ahead, hovered);
    this.point(this.hud.isBusy ? "default" : this.dragging ? "grabbing" : met ? "help" : hovered && !hovered.seats.length ? "pointer" : "grab");
    const keyed = this.hud.isBusy ? null : (this.target?.unit ?? null);
    const shown = this.units.filter((unit) => !unit.seat || unit.things.some((thing) => lit.has(thing)));
    this.hud.label(
      shown.map((unit) => ({ title: unit.title, at: this.view.toScreen(unit.top), under: unit.foot && this.view.toScreen(unit.foot), keyed: unit === keyed, click: !unit.seat })),
      this.beacons(keyed),
      this.dragging,
    );
  }

  private beacons(keyed: Unit | null) {
    if (this.world.options.beacons === "off") return [];
    return this.units
      .filter((unit) => unit.beacon && unit !== keyed)
      .map(({ title, from, to }) => {
        const { x, y } = this.view.toScreen(from);
        const end = this.view.toScreen(to);
        return { title, target: { x, y, wide: end.x - x, tall: end.y - y } };
      });
  }

  private point(cursor: string) {
    if (cursor === this.cursor) return;
    this.cursor = cursor;
    if (this.hud.covers(this.input.activePointer)) this.input.manager.defaultCursor = cursor;
    else this.input.setDefaultCursor(cursor);
  }

  private drawBodies() {
    const shape = ([x0, y0, x1, y1]: Box, gap = 0) =>
      [[x0 - gap, y0 - gap], [x1 + gap, y0 - gap], [x1 + gap, y1 + gap], [x0 - gap, y1 + gap]].map(([x, y]) => new Phaser.Math.Vector2(project(x, y)));
    this.bodies.clear().setVisible(this.world.options.bodies === "on");
    this.bodies.lineStyle(1, 0x50dc82, 0.8);
    for (const { box, near, host } of this.usables) if (box && !host) this.bodies.strokePoints(shape(box, near + this.at.half), true);
    this.bodies.fillStyle(0xd23c32, 0.45);
    for (const box of this.room.solids) this.bodies.fillPoints(shape(box), true);
  }
}
