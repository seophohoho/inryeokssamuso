import type { Box } from "@shared/logic/room";

interface Entry {
  on: boolean;
  pictures: string[];
  under?: boolean;
}

const ENTRIES: Entry[] = [
  { on: true, pictures: ["display_red"] },
  { on: true, pictures: ["wall_grand_board"] },
  { on: true, pictures: ["display_blue"] },
  { on: true, pictures: ["receptionist"] },
  { on: true, pictures: ["gacha_machine", "gacha_machine_back"] },
  { on: true, pictures: ["cafe_cashier"] },
  { on: true, pictures: ["wall_glass_door"] },
  { on: true, pictures: ["front_glass_door"], under: true },
  { on: true, pictures: ["wall_cafe_door"] },
  { on: true, pictures: ["front_cafe_door"], under: true },
  { on: true, pictures: ["park_gate"] },
  { on: true, pictures: ["park_front_gate"], under: true },
  { on: false, pictures: ["reception_desk", "reception_wing_left", "reception_wing_right"] },
  { on: false, pictures: ["wardrobe"] },
  { on: false, pictures: ["bookcase"] },
  { on: false, pictures: ["christmas_tree"] },
  { on: false, pictures: ["gift_red"] },
  { on: false, pictures: ["gift_green"] },
  { on: false, pictures: ["gift_pile"] },
  { on: false, pictures: ["globe"] },
  { on: false, pictures: ["hearth"] },
  { on: false, pictures: ["indoor_tree"] },
  { on: false, pictures: ["planter"] },
  { on: false, pictures: ["long_planter"] },
  { on: false, pictures: ["locker"] },
  { on: false, pictures: ["water_purifier"] },
  { on: false, pictures: ["wall_clock"] },
  { on: true, pictures: ["reading_chair", "reading_chair_back"] },
  { on: true, pictures: ["cafe_chair", "cafe_chair_back", "cafe_bentwood", "cafe_bentwood_back", "cafe_stool", "cafe_sofa", "cafe_sofa_back"] },
  { on: false, pictures: ["cafe_table", "cafe_table_long", "cafe_table_rect", "cafe_bar"] },
  { on: false, pictures: ["cafe_counter", "cafe_counter_one", "cafe_counter_corner"] },
  { on: false, pictures: ["cafe_showcase"] },
  { on: false, pictures: ["cafe_backbar", "cafe_backbar_one"] },
  { on: false, pictures: ["cafe_sink"] },
  { on: false, pictures: ["cafe_fridge"] },
  { on: false, pictures: ["cafe_display"] },
  { on: false, pictures: ["cafe_display_low"] },
  { on: false, pictures: ["cafe_plant"] },
  { on: false, pictures: ["cafe_palm"] },
  { on: false, pictures: ["cafe_snake_plant"] },
  { on: false, pictures: ["cafe_olive"] },
  { on: false, pictures: ["cafe_planter"] },
  { on: false, pictures: ["cafe_partition", "cafe_partition_low"] },
  { on: false, pictures: ["reading_desk"] },
  { on: false, pictures: ["tall_clock"] },
  { on: false, pictures: ["wall_uplight"] },
  { on: false, pictures: ["item_bell"] },
  { on: false, pictures: ["item_books_blue"] },
  { on: false, pictures: ["item_lamp"] },
  { on: false, pictures: ["item_laptop"] },
  { on: false, pictures: ["item_paper"] },
  { on: false, pictures: ["item_pen_cup"] },
  { on: false, pictures: ["item_vase"] },
  { on: true, pictures: ["sofa"] },
  { on: true, pictures: ["armchair", "armchair_back"] },
  { on: false, pictures: ["grand_table"] },
  { on: false, pictures: ["lounge_table"] },
  { on: false, pictures: ["lounge_planter"] },
  { on: false, pictures: ["low_tea_table"] },
  { on: false, pictures: ["brochure_stand"] },
  { on: false, pictures: ["item_succulent"] },
  { on: false, pictures: ["item_magazines"] },
  { on: true, pictures: ["park_bench", "park_bench_back"] },
];

const ENTRY = new Map<string, number>();
ENTRIES.forEach(({ on, pictures }, entry) => {
  if (on) for (const picture of pictures) ENTRY.set(picture, entry);
});

export const entryOf = (picture: string) => ENTRY.get(picture) ?? ENTRY.get(picture.replace(/_[cr]$/, "")) ?? null;

export const signsUnder = (entry: number | null) => entry !== null && ENTRIES[entry].under === true;

export interface Member {
  entry: number | null;
  box: Box | null;
}

const meets = (a: Box, b: Box) => a[0] <= b[2] && b[0] <= a[2] && a[1] <= b[3] && b[1] <= a[3];

export function gather<T extends Member>(things: T[]) {
  let units: T[][] = [];
  for (const thing of things) {
    const { entry, box } = thing;
    if (entry === null) continue;
    const joins = (unit: T[]) => unit.some((other) => other.entry === entry && box !== null && other.box !== null && meets(box, other.box));
    const joined = units.filter(joins);
    units = [...units.filter((unit) => !joined.includes(unit)), [...joined.flat(), thing]];
  }
  return units;
}
