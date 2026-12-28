import type * as Phaser from "phaser";
import { COMPASS, type Spot } from "@shared/logic/room";
import { BLUE } from "../ui/theme";
import { cutOf, type ClosetFile, type VehicleItem } from "./closet";
import { rideOf, type Look } from "./look";
import { bringSheets, rideKey, sheetKeys } from "./sheets";

const SHADOW = { key: "figure_shadow", width: 22, height: 11, color: 0x21151a, alpha: 0.4 };
const RIDE_SHADOW = "ride_shadow_";
const FOOT = Math.floor(SHADOW.height / 2) / SHADOW.height;
const UNDER = 0.1;
const OVER = 0.5;
const SMOKE = { gap: 6, up: 3, sway: 1, leap: 48, over: 0.1, step: 0.05 };
const HEADROOM = 10;
const BODY = { half: 11, tall: 48 };
const CROWN = { stand: 46, sit: 41, over: 0.09 };
const RIM = { under: 1e-3, sides: [[1, 0], [-1, 0], [0, 1], [0, -1]] };

interface Puff {
  images: Phaser.GameObjects.Image[];
  kind: number;
  born: number;
}

export interface Crown extends Spot {
  facing: string;
  depth: number;
}

interface Car {
  item: VehicleItem;
  back: Phaser.GameObjects.Image;
  front: Phaser.GameObjects.Image;
}

function shadowTexture(scene: Phaser.Scene) {
  const { key, width, height, color } = SHADOW;
  if (scene.textures.exists(key)) return key;
  const pen = scene.make.graphics({}, false).fillStyle(color);
  for (let y = 0; y < height; y++) {
    const up = (2 * y + 1) / height - 1;
    const half = Math.round((width / 2) * Math.sqrt(1 - up * up));
    pen.fillRect(width / 2 - half, y, half * 2, 1);
  }
  pen.generateTexture(key, width, height).destroy();
  return key;
}

const sway = () => (Math.random() * 2 - 1) * SMOKE.sway;

function tailOf(facing: string, far: number): Spot {
  const [right, down] = COMPASS[facing];
  const size = Math.hypot(right + down, down - right);
  return { x: (-2 * right * far) / size, y: (-down * far) / size };
}

function rideShadowTexture(scene: Phaser.Scene, { long, wide, ahead: lead }: VehicleItem["shadow"], facing: string) {
  const key = `${RIDE_SHADOW}${long}_${wide}_${lead}_${facing}`;
  if (scene.textures.exists(key)) return key;
  const [right, down] = COMPASS[facing];
  const size = Math.hypot(right + down, down - right);
  const ahead = { x: (right + down) / size, y: (down - right) / size };
  const reach = long + Math.abs(lead);
  const width = Math.ceil(reach * Math.SQRT2) * 2;
  const height = Math.ceil(reach * Math.SQRT1_2) * 2;
  const pen = scene.make.graphics({}, false).fillStyle(SHADOW.color);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const across = (x + 0.5 - width / 2) / 2;
      const under = y + 0.5 - height / 2;
      const floor = { x: under + across, y: under - across };
      const along = floor.x * ahead.x + floor.y * ahead.y - lead;
      const beside = floor.y * ahead.x - floor.x * ahead.y;
      if ((along / long) ** 2 + (beside / wide) ** 2 <= 1) pen.fillRect(x, y, 1, 1);
    }
  }
  pen.generateTexture(key, width, height).destroy();
  return key;
}

function landed(hooves: number[], from: number, to: number, phases: number) {
  for (let beat = to; beat > Math.max(from, to - phases); beat--) {
    const hoof = hooves.indexOf(beat % phases);
    if (hoof >= 0) return hoof;
  }
  return null;
}

export class Figure {
  private readonly shadow: Phaser.GameObjects.Image;
  private readonly images: Phaser.GameObjects.Image[] = [];
  private readonly rim: Phaser.GameObjects.Image[] = [];
  private car: Car | null = null;
  private readonly puffs: Puff[] = [];
  private trail = SMOKE.gap;
  private turn = 0;
  private action = "";
  private clock = 0;
  private frame = 0;
  private riding = false;
  hoof: number | null = null;
  depth = 0;
  private worn: Look | null = null;
  private wanted: Look | null = null;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly closet: ClosetFile,
    private readonly floor: number,
  ) {
    this.shadow = scene.add.image(0, 0, shadowTexture(scene)).setOrigin(0.5, FOOT).setAlpha(SHADOW.alpha).setDepth(floor);
  }

  get spot(): Spot {
    return { x: this.shadow.x, y: this.shadow.y };
  }

  get rise() {
    return this.riding && this.car ? Math.max(0, this.car.item.lift - HEADROOM) : 0;
  }

  get crown(): Crown {
    const { x, y } = this.spot;
    const [pose, facing] = this.action.split("_");
    const car = this.riding && this.car ? this.car.item : null;
    const tall = (car?.pose ?? pose) === "sit" ? CROWN.sit : CROWN.stand;
    return { x, y: y - (car?.lift ?? 0) - tall, facing, depth: this.depth + (car ? OVER : 0) + CROWN.over };
  }

  get pictures() {
    return this.riding && this.car ? [this.car.back, ...this.images, this.car.front] : this.images;
  }

  covers({ x, y }: Spot) {
    const { spot } = this;
    const foot = spot.y - (this.riding && this.car ? this.car.item.lift : 0);
    return Math.abs(x - spot.x) <= BODY.half && y >= foot - BODY.tall && y <= spot.y;
  }

  get looks() {
    return [this.worn, this.wanted].filter((look) => look !== null);
  }

  async wear(look: Look) {
    const turn = ++this.turn;
    this.wanted = look;
    await bringSheets(this.scene, this.closet, look);
    if (turn === this.turn && this.scene.scene.isActive()) this.dress(look);
  }

  dress(look: Look) {
    this.worn = look;
    if (this.wanted === look) this.wanted = null;
    const { anchor, frame_width: w, frame_height: h } = this.closet.shape;
    const keys = sheetKeys(this.scene, this.closet, look);
    while (this.images.length > keys.length) this.images.pop()!.destroy();
    keys.forEach((key, i) => {
      if (this.images[i]) this.images[i].setTexture(key, this.frame);
      else this.images.push(this.scene.add.image(0, 0, key, this.frame).setOrigin(anchor.x / w, anchor.y / h));
    });
    this.park(rideOf(this.closet, look), rideKey(this.scene, this.closet, look));
    if (this.action) this.stand(this.spot, this.action, 0);
    this.lift(this.depth);
  }

  glow(on: boolean) {
    const copies = on ? this.pictures.flatMap((image) => RIM.sides.map(([dx, dy]) => ({ image, dx, dy }))) : [];
    while (this.rim.length > copies.length) this.rim.pop()!.destroy();
    copies.forEach(({ image, dx, dy }, i) => {
      const { x, y, originX, originY } = image;
      this.rim[i] ??= this.scene.add.image(0, 0, image.texture.key).setTintFill(BLUE);
      this.rim[i].setTexture(image.texture.key, image.frame.name).setOrigin(originX, originY).setPosition(x + dx, y + dy).setDepth(this.depth - RIM.under);
    });
  }

  destroy() {
    this.turn++;
    this.glow(false);
    this.shadow.destroy();
    for (const { images } of this.puffs.splice(0)) images.forEach((image) => image.destroy());
    for (const image of this.images.splice(0)) image.destroy();
    this.park(null, null);
  }

  lift(depth: number) {
    this.depth = depth;
    const under = this.riding ? UNDER : 0;
    this.images.forEach((image, i) => image.setDepth(depth + under + i * 1e-2));
    this.car?.back.setDepth(depth);
    this.car?.front.setDepth(depth + OVER);
  }

  stand(spot: Spot, action: string, ms: number) {
    const x = Math.round(spot.x);
    const y = Math.round(spot.y);
    const from = this.spot;
    this.fade();
    const [pose, facing] = action.split("_");
    const riding = this.car !== null && pose !== "sit";
    const kept = action === this.action || (riding && this.action.startsWith(pose + "_"));
    const past = kept ? this.clock : null;
    this.clock = kept ? this.clock + ms : 0;
    this.hoof = null;
    this.action = action;
    const { animations, ride } = this.closet.shape;
    if (riding !== this.riding) this.mount(riding);
    this.shadow.setPosition(x, y).setVisible(pose !== "sit");
    if (!riding) {
      this.trail = SMOKE.gap;
      const { frames, fps } = animations[action];
      this.frame = frames[Math.floor((this.clock * fps) / 1000) % frames.length];
      for (const image of this.images) image.setPosition(x, y).setFrame(this.frame);
      return;
    }
    const { item, back, front } = this.car!;
    this.frame = animations[`${item.pose}_${facing}`].frames[0];
    for (const image of this.images) image.setPosition(x, y - item.lift).setFrame(this.frame);
    const cut = cutOf(this.closet, item);
    const beatAt = (clock: number) => Math.floor((clock * cut.fps) / 1000);
    const beat = beatAt(this.clock);
    const step = pose === "walk" ? cut.rest + (beat % cut.phases) : 0;
    if (pose === "walk") this.hoof = landed(item.hooves, past === null ? -1 : beatAt(past), beat, cut.phases);
    const first = (ride.directions.indexOf(facing) * (cut.rest + cut.phases) + step) * 2;
    back.setPosition(x, y).setFrame(first);
    front.setPosition(x, y).setFrame(first + 1);
    const under = rideShadowTexture(this.scene, item.shadow, facing);
    if (this.shadow.texture.key !== under) this.shadow.setTexture(under);
    if (pose === "walk" && item.smoke) this.puff(from, x, y, facing, item.shadow);
    else this.trail = SMOKE.gap;
  }

  private fade() {
    const { frames, layers, frame_ms: each } = this.closet.shape.ride.smoke;
    for (const puff of [...this.puffs]) {
      const frame = Math.floor((this.scene.time.now - puff.born) / each);
      if (frame < frames) puff.images.forEach((image, layer) => image.setFrame((puff.kind * layers + layer) * frames + frame));
      else this.puffs.splice(this.puffs.indexOf(puff), 1)[0].images.forEach((image) => image.destroy());
    }
  }

  private puff(from: Spot, x: number, y: number, facing: string, shadow: VehicleItem["shadow"]) {
    const { smoke } = this.closet.shape.ride;
    const moved = Math.hypot(x - from.x, y - from.y);
    if (moved > SMOKE.leap || !this.scene.textures.exists(smoke.file)) return;
    const tail = tailOf(facing, shadow.long - shadow.ahead);
    for (this.trail += moved; this.trail >= SMOKE.gap; this.trail -= SMOKE.gap) {
      const back = moved ? (this.trail - SMOKE.gap) / moved : 0;
      const at = { x: x + (from.x - x) * back + tail.x + sway(), y: y + (from.y - y) * back + tail.y - SMOKE.up + sway() };
      const kind = Math.floor(Math.random() * smoke.kinds);
      const images = Array.from({ length: smoke.layers }, (_, layer) =>
        this.scene.add
          .image(Math.round(at.x), Math.round(at.y), smoke.file, kind * smoke.layers * smoke.frames + layer * smoke.frames)
          .setOrigin(smoke.anchor.x / smoke.frame_width, smoke.anchor.y / smoke.frame_height)
          .setDepth(this.floor + SMOKE.over + layer * SMOKE.step),
      );
      this.puffs.push({ images, kind, born: this.scene.time.now });
    }
  }

  private park(item: VehicleItem | null, key: string | null) {
    if (!item || !key) {
      this.car?.back.destroy();
      this.car?.front.destroy();
      this.car = null;
      return;
    }
    const cut = cutOf(this.closet, item);
    const pinned = (image: Phaser.GameObjects.Image) => image.setOrigin(cut.anchor.x / cut.frame_width, cut.anchor.y / cut.frame_height);
    if (this.car) {
      this.car.item = item;
      pinned(this.car.back.setTexture(key, 0));
      pinned(this.car.front.setTexture(key, 1));
      return;
    }
    const layer = (frame: number) => pinned(this.scene.add.image(0, 0, key, frame)).setVisible(false);
    this.car = { item, back: layer(0), front: layer(1) };
  }

  private mount(riding: boolean) {
    this.riding = riding;
    this.car?.back.setVisible(riding);
    this.car?.front.setVisible(riding);
    if (riding) this.shadow.setOrigin(0.5);
    else this.shadow.setTexture(SHADOW.key).setOrigin(0.5, FOOT);
  }
}
