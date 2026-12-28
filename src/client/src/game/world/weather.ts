import type { Weather } from "@shared/types/contracts";

export type Sort = Weather["kind"];

export const WEATHERS: Record<Sort, string> = { clear: "맑음", cloudy: "구름 조금", overcast: "흐림", fog: "안개", rain: "비", snow: "눈", storm: "천둥번개" };

export const isWeather = (value: unknown): value is Sort => typeof value === "string" && Object.hasOwn(WEATHERS, value);
