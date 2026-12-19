import { buildRoom } from "../../../../shared/logic/room.js";
import { roomsFile } from "../../config.js";

export const maps = new Map(Object.keys(roomsFile.rooms).map((key) => [key, buildRoom(roomsFile, key)]));

export const ENTRANCE = { map_key: "guild_hall_example", x: 288, y: 480, direction: "N" } as const;
