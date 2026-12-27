export const SLOTS = ["body", "hair", "hat", "glasses", "top", "bottom", "shoes", "laptop", "vehicle"] as const;

export type Slot = (typeof SLOTS)[number];
export type Worn = Exclude<Slot, "laptop" | "vehicle">;

export const GOODS = [...SLOTS, "pet"] as const;

export type Goods = (typeof GOODS)[number];

export interface ClosetItem {
  name: string;
  bodies: string[];
}

export interface SheetItem extends ClosetItem {
  file: string;
  hat_file?: string;
}

export interface VehicleItem extends ClosetItem {
  file: string;
  lift: number;
  pose: string;
  steed: boolean;
  slim: boolean;
  mid: boolean;
  smoke: boolean;
  hooves: number[];
  shadow: { long: number; wide: number; ahead: number };
}

export interface PetItem extends ClosetItem {
  file: string;
  lift: number;
}

export interface PetShape {
  frame_width: number;
  frame_height: number;
  anchor: { x: number; y: number };
  directions: string[];
  animations: Record<string, { frames: number[]; fps: number }>;
}

export interface RideCut {
  frame_width: number;
  frame_height: number;
  anchor: { x: number; y: number };
  rest: number;
  phases: number;
  fps: number;
}

export interface RideShape extends RideCut {
  directions: string[];
  paint: string[];
  smoke: { file: string; frame_width: number; frame_height: number; anchor: { x: number; y: number }; frames: number; kinds: number; layers: number; frame_ms: number };
}

export interface ClosetFile {
  shape: {
    frame_width: number;
    frame_height: number;
    anchor: { x: number; y: number };
    directions: string[];
    animations: Record<string, { frames: number[]; fps: number }>;
    half: number;
    ride: RideShape;
    steed: RideCut;
    pet: PetShape;
  };
  items: Record<Worn, SheetItem[]> & Record<"laptop", ClosetItem[]> & Record<"vehicle", VehicleItem[]> & Record<"pet", PetItem[]>;
}

export const cutOf = ({ shape }: ClosetFile, { steed }: VehicleItem): RideCut => (steed ? shape.steed : shape.ride);

export const SLOT_TITLES: Record<Goods, string> = {
  body: "피부색",
  hair: "머리",
  hat: "모자",
  glasses: "안경",
  top: "윗옷",
  bottom: "아래옷",
  shoes: "신발",
  laptop: "노트북",
  vehicle: "탈것",
  pet: "펫",
};

export const BARE: Partial<Record<Goods, string>> = { hair: "민머리", hat: "안 씀", glasses: "안 씀", shoes: "맨발", vehicle: "안 탐", pet: "안 데려감" };
export const BY_BODY = ["hair", "top", "bottom", "shoes"] as const;

export function fitting(closet: ClosetFile, slot: Goods, body: string) {
  const items: ClosetItem[] = closet.items[slot];
  return items.filter((item) => slot === "body" || item.bodies.includes(body));
}
