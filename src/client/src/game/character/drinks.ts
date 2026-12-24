import config from "@shared/config/drinks.json";
import type { DrinkEffect, DrinksConfig } from "@shared/types/contracts";

const { drinks, speed_multiplier, study_bonus_per_minute } = config as DrinksConfig;

export type Drink = DrinksConfig["drinks"][number];

export const DRINKS = drinks;
export const BOOST = speed_multiplier;

export const EFFECTS: Record<DrinkEffect, { title: string; words: string }> = {
  SPEED: { title: "이동 속도", words: `걷기와 뛰기 속도 ${speed_multiplier}배` },
  STUDY: { title: "공부 포인트", words: `공부 1분마다 ${study_bonus_per_minute}포인트 더` },
};

export const effectWords = ({ effect }: Drink) => EFFECTS[effect].words;
