import * as Phaser from "phaser";
import realtime from "@shared/config/realtime.json";
import { closetFile, roomsFile } from "../assets";
import { Figure } from "../character/figure";
import { dropSheets, queueSheets } from "../character/sheets";
import type { HudScene } from "../hud/hud";
import { BLUE } from "../ui/theme";
import { sortByFloor } from "./depth";
import { listen } from "./gestures";
import type { Action } from "./keys";
import { FACILITIES, nameOf } from "./names";
import { advance, buildRoom, project, type Box, type Placed, type Room, type Seat, type Spot, type Trip, type Walker } from "./room";
import { isNear, lightUp, pickTarget, type Usable } from "./rules";
import { entryOf, gather, signsUnder, type Member } from "./usables";
import { View } from "./view";
import type { World } from "./world";

const ENTRANCE: Trip = { room: "guild_hall_example", x: 288, y: 480, facing: "N" };
const FADE = 160;
const DARK = [0x2e, 0x2e, 0x30] as const;
const WALK = realtime.move_speed_px_per_s;
const RUN = realtime.run_speed_px_per_s;
const WALL = 112;
const SORTED = 1000;
const FRONT = 5000;
const RELEASE = 90;
const HEAD = 54;
const OPENING = 220;
const TYPED = 450;
const WAYS: Partial<Record<Action, [number, number]>> = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
const COMPASS: Record<string, [number, number]> = { S: [0, 1], SW: [-1, 1], W: [-1, 0], NW: [-1, -1], N: [0, -1], NE: [1, -1], E: [1, 0], SE: [1, 1] };

type Picture = Phaser.GameObjects.Image | Phaser.GameObjects.Sprite;

interface Unit {
  title: string;
  things: Thing[];
  top: Spot;
  foot: Spot | null;
  seat: boolean;
}

export interface Thing extends Usable, Member {
  name: string;
  to: string | null;
  trip: Trip | null;
  unit: Unit | null;
  facility: string | null;
  image: Picture;
  outline: Phaser.GameObjects.Image | null;
  crown: number;
  host: Thing | null;
  riders: Thing[];
  depth: number;
  seat: Seat | null;
}

interface Seated {
  chair: Thing;
  desk: Thing;
  laptop: Phaser.GameObjects.Image;
  clock: number;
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
  private readonly held = new Map<string, [number, number]>();
  private dragging = false;
  private grabbing = false;
  private walking = false;
  private target: Thing | null = null;
  private seated: Seated | null = null;
  private trip = ENTRANCE;
  private zoom?: number | null;
  private leaving = false;
  private facing = "N";
  private turning = 0;
  private cursor = "";
  private at!: Walker;
  private release = () => {};
  private readonly onPlayer = () => this.figure.spot;

  constructor(private readonly world: World) {
    super("hall");
  }

  init({ trip = ENTRANCE, zoom }: { trip?: Trip; zoom?: number | null }) {
    this.trip = trip;
    this.zoom = zoom;
    this.leaving = false;
    this.things = [];
    this.furniture = [];
    this.units = [];
    this.usables = [];
    this.target = null;
    this.seated = null;
    this.dragging = this.grabbing = this.walking = false;
    this.facing = this.trip.facing;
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
    this.at = { x, y, half: closet.shape.half };
    this.placeRoom();
    this.figure = new Figure(this, closet, this.room.layers.filter(({ name }) => name.startsWith("floor")).length - 0.5);
    this.figure.dress(this.world.look);
    this.stand(false, 0);
    this.bodies = this.add.graphics().setDepth(FRONT * 2);
    this.drawBodies();

    const { cols, rows } = this.room;
    if (this.trip !== ENTRANCE) this.cameras.main.fadeIn(FADE, ...DARK);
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
      tap: (p) => this.click(this.aim(p)),
    });

    const change = () => this.drawBodies();
    const wear = () => void this.wear();
    const blur = () => this.held.clear();
    this.world.events.on("option", change).on("wear", wear);
    this.game.events.on(Phaser.Core.Events.BLUR, blur);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.world.events.off("option", change).off("wear", wear);
      this.game.events.off(Phaser.Core.Events.BLUR, blur);
    });
  }

  press(action: Action, { code, repeat }: KeyboardEvent) {
    if (this.leaving) return;
    const way = WAYS[action];
    if (way && !(repeat && this.seated)) this.held.set(code, way);
    if (action !== "use" || repeat) return;
    if (this.seated) this.rise();
    else if (this.target) this.use(this.target);
  }

  lift(code: string) {
    this.held.delete(code);
  }

  rest() {
    this.held.clear();
  }

  get roomName() {
    return this.room.name;
  }

  update(_: number, ms: number) {
    this.release();
    const [x, y] = this.hud.isBusy || this.leaving ? [0, 0] : this.heading();
    const speed = this.world.running ? RUN : WALK;
    const before = this.walking;
    this.walking = false;
    if (x || y) {
      this.rise();
      const next = Object.keys(COMPASS).find((key) => COMPASS[key][0] === x && COMPASS[key][1] === y)!;
      this.turn(next, ms);
      const reach = ((speed * Math.min(ms, 50)) / 1000) / Math.hypot(x + y, y - x);
      const to = advance(this.room, this.at, (x + y) * reach, (y - x) * reach);
      this.walking = Math.hypot(to.x - this.at.x, to.y - this.at.y) > 0.01;
      this.at = to;
    } else {
      this.turning = 0;
    }
    if (this.seated) this.settle(this.seated, ms);
    else this.stand(this.walking, (ms * speed) / WALK);
    if (this.walking && !before) this.view.lookAt(this.onPlayer);
    this.view.update(ms);
    const { spot } = this.figure;
    this.hud.follow(this.view.toScreen({ x: spot.x, y: spot.y - HEAD }));
    if (!this.leaving) this.light();
  }

  private async wear() {
    const { look } = this.world;
    await this.figure.wear(look);
    if (look === this.world.look && !this.hud.isBusy) dropSheets(this, closetFile(this), [look]);
  }

  private place({ key, piece, flip, x, y, boxes, facility, to, trip, seat }: Placed): Thing {
    const spot = project(x, y);
    const left = Math.floor(spot.x - piece.w / 2);
    const top = Math.floor(spot.y - (piece.centered ? piece.h / 2 : piece.h));
    const add = (frame: string) => this.add.image(left, top, "hall", frame).setOrigin(0).setFlipX(flip);
    const image = piece.frames ? this.animate(key, piece.frames, left, top).setFlipX(flip) : add(key);
    const entry = piece.outline ? entryOf(piece.name) : null;
    const outline = piece.outline && entry !== null ? add(piece.outline).setVisible(false).setTint(BLUE) : null;
    const thing: Thing = { name: piece.name, facility, to, trip, image, outline, crown: piece.crown, box: boxes[0] ?? null, near: piece.near ?? 0, host: null, riders: [], depth: NaN, entry, unit: null, seat };
    if (piece.outline) this.things.push(thing);
    return thing;
  }

  private animate(key: string, frames: [string, number][], left: number, top: number) {
    if (!this.anims.exists(key)) {
      this.anims.create({ key, frames: frames.map(([frame, duration]) => ({ key: "hall", frame, duration })), repeat: -1 });
    }
    return this.add.sprite(left, top, "hall", key).setOrigin(0).play(key);
  }

  private placeRoom() {
    const { layers } = this.room;
    const firstSorted = layers.findIndex(({ sorted }) => sorted);
    layers.forEach((layer, n) => {
      if (layer.sorted) return;
      const base = (firstSorted < 0 || n < firstSorted ? 0 : FRONT) + n;
      layer.things.forEach((thing, i) => this.raise(this.place(thing), base + i * 1e-3));
    });
    const sorted = layers.filter((layer) => layer.sorted).flatMap(({ things }) => things);
    this.furniture = sorted.filter(({ boxes }) => boxes.length).map((thing) => this.place(thing));
    const order = this.sorted(this.furniture);
    const loose = sorted.filter(({ boxes }) => !boxes.length).sort((a, b) => a.x + a.y - b.x - b.y);
    for (const placed of loose) {
      const thing = this.place(placed);
      const foot = project(placed.x, placed.y);
      const host = order.filter(({ image }) => this.isSolid(image, foot.x, foot.y - 2)).pop() ?? null;
      thing.host = host;
      thing.box = host ? host.box : [placed.x - 1, placed.y - 1, placed.x, placed.y];
      if (host) {
        thing.near = host.near;
        host.riders.push(thing);
      } else {
        this.furniture.push(thing);
      }
    }
    this.units = gather(this.things).map((things) => this.unite(things));
    this.usables = this.units.flatMap(({ things }) => things);
  }

  private unite(things: Thing[]) {
    const left = Math.min(...things.map(({ image }) => image.x));
    const right = Math.max(...things.map(({ image }) => image.x + image.width));
    const tops = things.map(({ image, crown }) => {
      const middle = image.x + image.width / 2;
      for (let y = image.y + crown; y < image.y + image.height; y++) if (this.isSolid(image, middle, y)) return y;
      return image.y + crown;
    });
    const centre = (left + right) / 2;
    const under = things.some(({ entry }) => signsUnder(entry));
    const unit: Unit = {
      title: this.titleOf(things.find(({ facility, to }) => facility || to) ?? things[0]),
      things,
      top: { x: centre, y: Math.min(...tops) },
      foot: under ? { x: centre, y: Math.max(...things.map(({ image }) => image.y + image.height)) } : null,
      seat: things.some(({ seat }) => seat),
    };
    for (const thing of things) thing.unit = unit;
    return unit;
  }

  private sorted(things: Thing[]) {
    return sortByFloor(things.map((thing) => ({ thing, box: thing.box! }))).map(({ thing }) => thing);
  }

  private raise(thing: Thing, depth: number) {
    if (thing.depth === depth) return;
    thing.depth = depth;
    thing.image.setDepth(depth);
    thing.outline?.setDepth(depth + 1e-4);
    thing.riders.forEach((rider, i) => this.raise(rider, depth + (i + 1) * 1e-2));
  }

  private stand(walking: boolean, ms: number) {
    const { x, y, half } = this.at;
    this.figure.stand(project(x, y), (walking ? "walk_" : "idle_") + this.facing, ms);
    const me = { thing: null, box: [x - half, y - half, x + half, y + half] as Box };
    sortByFloor<{ thing: Thing | null; box: Box }>([...this.furniture.map((thing) => ({ thing, box: thing.box! })), me]).forEach(({ thing }, i) => {
      if (thing) this.raise(thing, SORTED + i);
      else this.figure.lift(SORTED + i);
    });
  }

  private settle(seated: Seated, ms: number) {
    const { chair, desk, laptop } = seated;
    const { facing, laptop: { opening, typing }, ...spot } = chair.seat!;
    const typed = seated.clock - opening.length * OPENING;
    laptop.setFrame(typed < 0 ? opening[Math.floor(seated.clock / OPENING)] : typing[Math.floor(typed / TYPED) % typing.length]);
    seated.clock += ms;
    this.figure.stand(project(spot.x, spot.y), "sit_" + facing, typed < 0 ? 0 : ms);
    this.sorted(this.furniture).forEach((thing, i) => this.raise(thing, SORTED + i));
    this.figure.lift(chair.depth + (facing.startsWith("S") ? 0.5 : -0.5));
    laptop.setDepth(desk.depth + 0.25);
  }

  private sit(chair: Thing) {
    this.held.clear();
    const { x, y, opening } = chair.seat!.laptop;
    const top = project(x, y);
    const desk = this.sorted(this.furniture).filter((thing) => !thing.seat && this.isSolid(thing.image, top.x, top.y - 2)).pop() ?? chair;
    const laptop = this.add.image(Math.round(top.x), Math.floor(top.y), "hall", opening[0]).setOrigin(0.5, 1).setFlipX(chair.image.flipX);
    this.seated = { chair, desk, laptop, clock: 0 };
    this.world.study.start();
  }

  private rise() {
    if (!this.seated) return;
    this.seated.laptop.destroy();
    this.seated = null;
    this.world.study.stop();
  }

  private isSolid(image: Picture, x: number, y: number) {
    const u = Math.floor(x) - image.x;
    const v = Math.floor(y) - image.y;
    if (u < 0 || v < 0 || u >= image.width || v >= image.height) return false;
    return this.textures.getPixelAlpha(image.flipX ? image.width - 1 - u : u, v, "hall", image.frame.name) > 0;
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

  private click(thing: Thing | null) {
    if (thing && !thing.seat && !this.leaving) this.use(thing);
  }

  private use(thing: Thing) {
    this.held.clear();
    if (thing.seat) {
      if (isNear(this.at, thing)) this.sit(thing);
    } else if (thing.trip) {
      this.travel(thing.trip);
    } else {
      this.hud.use(thing.facility, this.titleOf(thing));
    }
  }

  private travel(trip: Trip) {
    this.rise();
    this.leaving = true;
    this.hud.label([]);
    const camera = this.cameras.main;
    camera.once(Phaser.Cameras.Scene2D.Events.FADE_OUT_COMPLETE, () => this.scene.restart({ trip, zoom: this.view.scale }));
    camera.fadeOut(FADE, ...DARK);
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

  private turn(next: string, ms: number) {
    const releasing = next.length < this.facing.length && this.facing.includes(next);
    this.turning = releasing ? this.turning + ms : 0;
    if (releasing && this.turning < RELEASE) return;
    this.facing = next;
    this.turning = 0;
  }

  private light() {
    const [x, y] = COMPASS[this.facing];
    const size = Math.hypot(x + y, y - x);
    const { activePointer: mouse, manager } = this.input;
    const aimed = mouse.event && !mouse.wasTouch && manager.isOver && !this.dragging && !this.hud.isBusy && !this.hud.covers(mouse);
    const hovered = aimed ? this.aim(mouse) : null;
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
    this.point(this.hud.isBusy ? "default" : this.dragging ? "grabbing" : hovered && !hovered.seat ? "pointer" : "grab");
    const keyed = this.hud.isBusy ? null : (this.target?.unit ?? null);
    const shown = this.units.filter((unit) => !unit.seat || unit.things.some((thing) => lit.has(thing)));
    this.hud.label(shown.map((unit) => ({ title: unit.title, at: this.view.toScreen(unit.top), under: unit.foot && this.view.toScreen(unit.foot), keyed: unit === keyed, click: !unit.seat })));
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
