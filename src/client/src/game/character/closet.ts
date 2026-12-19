export const SLOTS = ["body", "hair", "hat", "glasses", "top", "bottom", "shoes", "laptop"] as const;

export type Slot = (typeof SLOTS)[number];
export type Worn = Exclude<Slot, "laptop">;

export interface ClosetItem {
  name: string;
  bodies: string[];
}

export interface SheetItem extends ClosetItem {
  file: string;
  hat_file?: string;
}

export interface ClosetFile {
  shape: {
    frame_width: number;
    frame_height: number;
    anchor: { x: number; y: number };
    directions: string[];
    animations: Record<string, { frames: number[]; fps: number }>;
    half: number;
  };
  items: Record<Worn, SheetItem[]> & Record<"laptop", ClosetItem[]>;
}

export const SLOT_TITLES: Record<Slot, string> = {
  body: "피부색",
  hair: "머리",
  hat: "모자",
  glasses: "안경",
  top: "윗옷",
  bottom: "아래옷",
  shoes: "신발",
  laptop: "노트북",
};

export const BARE: Partial<Record<Slot, string>> = { hair: "민머리", hat: "안 씀", glasses: "안 씀", shoes: "맨발" };
export const BY_BODY = ["hair", "top", "bottom", "shoes"] as const;

export function fitting(closet: ClosetFile, slot: Slot, body: string) {
  const items: ClosetItem[] = closet.items[slot];
  return items.filter((item) => slot === "body" || item.bodies.includes(body));
}
