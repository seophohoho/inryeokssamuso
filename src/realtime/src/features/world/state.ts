import { Encoder, MapSchema, Schema, type, view } from "@colyseus/schema";
import type { Outfit as OutfitData } from "../../../../shared/types/contracts.js";

Encoder.BUFFER_SIZE = 512 * 1024;

export class Outfit extends Schema {
  @type("string") hair?: string;
  @type("string") hair_color?: string;
  @type("string") hat?: string;
  @type("string") glasses?: string;
  @type("string") top!: string;
  @type("string") bottom!: string;
  @type("string") shoes?: string;
  @type("string") laptop?: string;
}

export class Player extends Schema {
  @type("string") user_id!: string;
  @type("string") nickname!: string;
  @type("string") avatar_key!: string;
  @type("string") skin_color!: string;
  @type(Outfit) outfit!: Outfit;
  @type("number") x!: number;
  @type("number") y!: number;
  @type("string") direction!: string;
  @type("boolean") moving!: boolean;
  @type("uint32") input_seq!: number;
}

export class Seat extends Schema {
  @type("string") user_id!: string;
  @type("string") started_at!: string;
}

export class MapState extends Schema {
  @type({ map: Player }) players = new MapSchema<Player>();
  @type({ map: Seat }) seats = new MapSchema<Seat>();
}

export class WorldState extends Schema {
  @type("uint8") channel_no!: number;
  @view() @type({ map: MapState }) maps = new MapSchema<MapState>();
}

export function toOutfit(data: OutfitData): Outfit {
  return new Outfit().assign(Object.fromEntries(Object.entries(data).filter(([, value]) => value !== null)));
}
