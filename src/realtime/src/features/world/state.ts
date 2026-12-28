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
  @type("string") vehicle?: string;
  @type("string") vehicle_color?: string;
  @type("boolean") riding?: boolean;
}

export class Player extends Schema {
  @type("string") user_id!: string;
  @type("string") nickname!: string;
  @type("string") avatar_key!: string;
  @type("string") skin_color!: string;
  @type(Outfit) outfit!: Outfit;
  @type("float64") x!: number;
  @type("float64") y!: number;
  @type("string") direction!: string;
  @type("string") heading!: string;
  @type("boolean") moving!: boolean;
  @type("boolean") run!: boolean;
  @type("float64") moved_at!: number;
  @type("uint32") epoch!: number;
  @type("string") drink_key!: string;
  @type("float64") drink_until!: number;
}

export class Seat extends Schema {
  @type("string") user_id!: string;
  @type("string") started_at?: string;
}

export class WalkingPet extends Schema {
  @type("string") pet_key!: string;
  @type("string") nickname!: string;
  @type("float32") x!: number;
  @type("float32") y!: number;
  @type("float32") vx!: number;
  @type("float32") vy!: number;
  @type("string") direction!: string;
  @type("float64") moved_at!: number;
  @type("boolean") carried!: boolean;
}

export class MapState extends Schema {
  @type({ map: Player }) players = new MapSchema<Player>();
  @type({ map: Seat }) seats = new MapSchema<Seat>();
  @type({ map: WalkingPet }) pets = new MapSchema<WalkingPet>();
}

export class Weather extends Schema {
  @type("string") kind!: string;
  @type("int8") temperature!: number;
}

export class WorldState extends Schema {
  @type("uint8") channel_no!: number;
  @view() @type({ map: MapState }) maps = new MapSchema<MapState>();
  @type(Weather) weather?: Weather;
}

export function toOutfit(data: OutfitData): Outfit {
  return new Outfit().assign(Object.fromEntries(Object.entries(data).filter(([, value]) => value !== null)));
}
