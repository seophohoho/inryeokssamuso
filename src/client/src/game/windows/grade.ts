import type * as Phaser from "phaser";
import config from "@shared/config/gacha.json";
import { text } from "../ui/flow";
import { ACCENT, BARK, SIZE, WINE } from "../ui/theme";

const NAMES = new Map(config.grades.map(({ grade, name }) => [grade, name]));
const COLORS: Record<string, string> = { COMMON: BARK, RARE: ACCENT, EPIC: "#5c3880", LEGENDARY: WINE };

export const gradeText = (scene: Phaser.Scene, grade: string, size: number = SIZE.small) => text(scene, NAMES.get(grade) ?? grade, { size, color: COLORS[grade] });
