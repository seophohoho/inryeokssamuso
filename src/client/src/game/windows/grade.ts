import * as Phaser from "phaser";
import config from "@shared/config/gacha.json";
import { text } from "../ui/flow";
import { AMBER, NAVY, ORCHID, SIZE, STONE } from "../ui/theme";

const NAMES = new Map(config.grades.map(({ grade, name }) => [grade, name]));
const COLORS: Record<string, string> = { COMMON: STONE, RARE: NAVY, EPIC: ORCHID, LEGENDARY: AMBER };
const RIM = { inset: 6, thick: 6 };

export const gradeText = (scene: Phaser.Scene, grade: string, size: number = SIZE.small) => text(scene, NAMES.get(grade) ?? grade, { size, color: COLORS[grade] });

export const isRimmed = (grade: string) => grade !== "COMMON";

export function gradeRim(scene: Phaser.Scene, grade: string, wide: number, tall: number) {
  const { color } = Phaser.Display.Color.HexStringToColor(COLORS[grade]);
  const edge = RIM.inset + RIM.thick / 2;
  return new Phaser.GameObjects.Graphics(scene).lineStyle(RIM.thick, color).strokeRect(edge, edge, wide - edge * 2, tall - edge * 2);
}
