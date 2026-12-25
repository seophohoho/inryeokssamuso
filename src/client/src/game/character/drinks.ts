import config from "@shared/config/drinks.json";
import points from "@shared/config/points.json";
import type { DrinksConfig } from "@shared/types/contracts";

export type Drink = DrinksConfig["drinks"][number];

export const DRINKS: Drink[] = (config as DrinksConfig).drinks;
export const BOOSTS = Object.fromEntries(DRINKS.map(({ drink_key, speed_multiplier }) => [drink_key, speed_multiplier]));

export const drinkIcon = ({ drink_key }: Drink) => `drink_${drink_key}`;

const timesOf = (bonus: number) => Number((1 + bonus / points.study_points_per_minute).toFixed(1));

export const effectsOf = ({ study_bonus_per_minute: bonus, speed_multiplier: boost }: Drink) => [
  ...(bonus ? [["공부 포인트", `${timesOf(bonus)}배`]] : []),
  ...(boost > 1 ? [["걷기·뛰기", `${boost}배`]] : []),
];
