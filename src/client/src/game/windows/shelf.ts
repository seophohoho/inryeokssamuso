import * as Phaser from "phaser";
import { gradeOf } from "../character/catalog";
import type { Goods } from "../character/closet";
import { dyeOnto, HAIR, PAINT, type Shades } from "../character/dye";
import { icon, outline, text, type Flow, type Node } from "../ui/flow";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import { INK, PAPER, SIZE, SOFT } from "../ui/theme";
import type { WindowScene } from "../ui/window";
import { gradeRim, gradeText, isRimmed } from "./grade";

const DYED = { hair: { from: "shelf_hair", onto: "shelf_hair_dyed", shades: HAIR }, vehicle: { from: "shelf_vehicle", onto: "shelf_vehicle_dyed", shades: PAINT } } satisfies Partial<
  Record<Goods, { from: string; onto: string; shades: Shades }>
>;
const STANDLESS = new Set<Goods>(["body", "laptop", "vehicle", "pet"]);
const SMALL = { box: 108, picture: 96, columns: 6 };
const LARGE = { box: 222, picture: 192, columns: 3 };
const PRICE = 30;
const GAP = 6;
const CORNER = { plain: 6, rimmed: 15 };
const LIFT = { plain: 6, rimmed: 12 };

interface Tiles {
  shell: WindowScene;
  names: (string | null)[];
  tall: number;
  chosen: () => string | null;
  pick: (name: string | null) => void;
  tip: (flow: Flow, name: string | null) => void;
  price?: (name: string) => { words: string; owned: boolean };
  large?: boolean;
  pictures: (name: string | null) => string[][];
  grade?: (name: string) => string | undefined;
}

interface Rack extends Omit<Tiles, "pictures" | "grade"> {
  slot: Goods;
  body: string;
  graded?: boolean;
}

export function dyeShelf({ textures }: Phaser.Scene, slot: keyof typeof DYED, color: string | null) {
  const { from, onto, shades } = DYED[slot];
  const source = textures.get(from);
  const image = source.getSourceImage() as HTMLImageElement;
  if (!textures.exists(onto)) {
    const made = textures.createCanvas(onto, image.width, image.height)!;
    for (const name of source.getFrameNames()) {
      const { cutX, cutY, cutWidth, cutHeight } = source.get(name);
      made.add(name, 0, cutX, cutY, cutWidth, cutHeight);
    }
  }
  const canvas = textures.get(onto) as Phaser.Textures.CanvasTexture;
  dyeOnto(canvas.context, image, color ? { shades, color } : null);
  canvas.refresh().setFilter(Phaser.Textures.FilterMode.NEAREST);
}

export function picturesOf(slot: Goods, body: string, name: string | null) {
  return [...(STANDLESS.has(slot) ? [] : [["shelf", `stand/${slot}/${body}`]]), ...(name ? [[slot === "hair" || slot === "vehicle" ? DYED[slot].onto : "shelf", `${slot}/${name}`]] : [])];
}

export function drawShelf(flow: Flow, { slot, body, graded, ...tiles }: Rack) {
  return drawTiles(flow, { ...tiles, pictures: (name) => picturesOf(slot, body, name), grade: graded ? (name) => gradeOf(slot, name) : undefined });
}

export function drawTiles(flow: Flow, { shell, names, tall: room, chosen, pick, tip, price, large, pictures, grade: gradeFor }: Tiles) {
  const { box, scene } = flow;
  const { box: size, picture: side, columns } = large ? LARGE : SMALL;
  const tall = size + (price ? PRICE : 0);
  const spot = (i: number) => ({ x: flow.x + (i % columns) * (size + GAP), y: flow.y + Math.floor(i / columns) * (tall + GAP) });
  const slots = names.map((name, i) => {
    const { x, y } = spot(i);
    const skin = new Skin(scene, "slot", size, tall).setPosition(x, y);
    box.add(skin);
    const grade = name ? gradeFor?.(name) : undefined;
    const rimmed = grade !== undefined && isRimmed(grade);
    if (rimmed) box.add(gradeRim(scene, grade, size, tall).setPosition(x, y));
    for (const [atlas, frame] of pictures(name)) {
      const picture = new Phaser.GameObjects.Image(scene, 0, 0, atlas, frame).setOrigin(0);
      picture.setScale(side / Math.max(picture.width, picture.height));
      box.add(picture.setPosition(x + (size - picture.displayWidth) / 2, y + (size - picture.displayHeight) / 2));
    }
    if (grade) {
      const corner = rimmed ? CORNER.rimmed : CORNER.plain;
      box.add(outline(gradeText(scene, grade), PAPER).setPosition(x + corner, y + corner));
    }
    if (name && price) {
      const { words, owned } = price(name);
      const line: Node[] = [icon(scene, owned ? "tick" : "coin"), text(scene, words, { size: SIZE.small, bold: true, color: owned ? SOFT : INK })];
      const wide = line[0].displayWidth + 9 + line[1].displayWidth;
      const middle = y + size + PRICE / 2 - (rimmed ? LIFT.rimmed : LIFT.plain);
      line[0].setPosition(x + Math.round((size - wide) / 2), Math.round(middle - line[0].displayHeight / 2));
      line[1].setPosition(line[0].x + line[0].displayWidth + 9, Math.round(middle - line[1].displayHeight / 2));
      box.add(line);
    }
    const shade = (hovered: boolean) => skin.dress(name === chosen() ? "slot_on" : hovered ? "slot_hover" : "slot");
    onTap(skin, () => pick(name));
    skin.on("pointerover", () => {
      shade(true);
      shell.tip(skin, (words) => tip(words, name));
    });
    skin.on("pointerout", () => {
      shade(false);
      shell.tip(null);
    });
    return shade;
  });
  const lines = Math.max(large ? 0 : Math.floor((room - 12 + GAP) / (tall + GAP)), Math.ceil(names.length / columns));
  for (let i = names.length; i < (large ? 0 : lines * columns); i++) {
    const { x, y } = spot(i);
    box.add(new Skin(scene, "slot_empty", size, tall).setPosition(x, y));
  }
  flow.y += lines * (tall + GAP) - GAP;
  const refresh = () => slots.forEach((shade) => shade(false));
  refresh();
  return refresh;
}
