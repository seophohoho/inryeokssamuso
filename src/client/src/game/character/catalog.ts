import catalog from "@shared/config/items.json";
import type { Goods } from "./closet";

const PRICES = new Map(catalog.items.map(({ item_key, price }) => [item_key, price]));
const GRADES = new Map(catalog.items.map(({ item_key, grade }) => [item_key, grade]));
const STARTERS = new Set(catalog.items.filter((item) => item.starter).map(({ item_key }) => item_key));

export const itemKey = (slot: Goods, name: string) => `${slot}/${name}`;
export const priceOf = (slot: Goods, name: string) => PRICES.get(itemKey(slot, name)) ?? 0;
export const gradeOf = (slot: Goods, name: string) => GRADES.get(itemKey(slot, name));
export const isStarter = (slot: Goods, name: string) => STARTERS.has(itemKey(slot, name));
