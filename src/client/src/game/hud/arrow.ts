import * as Phaser from "phaser";
import { PX } from "../size";

const EAST = [
  ".....#.....",
  ".....##....",
  ".....###...",
  ".....####..",
  "##########.",
  "###########",
  "##########.",
  ".....####..",
  ".....###...",
  ".....##....",
  ".....#.....",
];
const SOUTH_EAST = [
  "...........",
  "...#.......",
  "..###....#.",
  ".#####..##.",
  "..#####.##.",
  "...#######.",
  "....######.",
  ".....#####.",
  "....######.",
  "...#######.",
  "...........",
];
const WAYS = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]] as const;
const RIM = "#21151a";
const FILL = "#2f5bea";
const SHINE = "#4882ff";

const turned = (rows: string[]) => rows.map((_, y) => rows.map((row) => row[y]).reverse().join(""));

function shapeOf(turn: number) {
  let rows = turn % 2 ? SOUTH_EAST : EAST;
  for (let i = 0; i < Math.floor(turn / 2); i++) rows = turned(rows);
  return rows;
}

function arrowTexture(scene: Phaser.Scene, turn: number) {
  const key = `arrow:${turn}`;
  if (scene.textures.exists(key)) return key;
  const rows = shapeOf(turn);
  const size = rows.length + 2;
  const isFilled = (x: number, y: number) => rows[y - 1]?.[x - 1] === "#";
  const canvas = scene.textures.createCanvas(key, size, size)!;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const isRim = isFilled(x - 1, y) || isFilled(x + 1, y) || isFilled(x, y - 1) || isFilled(x, y + 1);
      if (!isFilled(x, y) && !isRim) continue;
      canvas.context.fillStyle = !isFilled(x, y) ? RIM : isFilled(x, y - 1) ? FILL : SHINE;
      canvas.context.fillRect(x, y, 1, 1);
    }
  }
  canvas.refresh().setFilter(Phaser.Textures.FilterMode.NEAREST);
  return key;
}

export class Arrow extends Phaser.GameObjects.Image {
  way: (typeof WAYS)[number] = WAYS[0];

  constructor(scene: Phaser.Scene) {
    super(scene, 0, 0, arrowTexture(scene, 0));
    this.setOrigin(0).setScale(PX);
  }

  aim(angle: number) {
    const turn = Phaser.Math.Wrap(Math.round((angle / (Math.PI * 2)) * WAYS.length), 0, WAYS.length);
    this.way = WAYS[turn];
    return this.setTexture(arrowTexture(this.scene, turn));
  }
}
