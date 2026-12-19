import catalog from "@shared/config/items.json";
import type { Slot } from "./closet";

const PRICES = new Map(catalog.items.map(({ item_key, price }) => [item_key, price]));
const STARTERS = new Set(catalog.items.filter((item) => item.starter).map(({ item_key }) => item_key));

export const itemKey = (slot: Slot, name: string) => `${slot}/${name}`;
export const priceOf = (slot: Slot, name: string) => PRICES.get(itemKey(slot, name)) ?? 0;
export const isStarter = (slot: Slot, name: string) => STARTERS.has(itemKey(slot, name));
