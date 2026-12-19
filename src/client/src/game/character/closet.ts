export const SLOTS = ["body", "hair", "hat", "glasses", "top", "bottom", "shoes"] as const;

export type Slot = (typeof SLOTS)[number];

export interface ClosetItem {
  name: string;
  bodies: string[];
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
  items: Record<Slot, ClosetItem[]>;
}

export const SLOT_TITLES: Record<Slot, string> = {
  body: "피부색",
  hair: "머리",
  hat: "모자",
  glasses: "안경",
  top: "윗옷",
  bottom: "아래옷",
  shoes: "신발",
};

export const BARE: Partial<Record<Slot, string>> = { hair: "민머리", hat: "안 씀", glasses: "안 씀", shoes: "맨발" };
export const BY_BODY = ["hair", "top", "bottom", "shoes"] as const;

export const fitting = (closet: ClosetFile, slot: Slot, body: string) => closet.items[slot].filter((item) => slot === "body" || item.bodies.includes(body));
