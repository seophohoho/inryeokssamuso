import type { Weather } from "../../../../shared/types/contracts.js";
import { realtimeConfig } from "../../config.js";
import { recordError } from "../../shared/errorLog.js";

type Kind = Weather["kind"];

const CODES: Record<Kind, number[]> = {
  clear: [0, 1],
  cloudy: [2],
  overcast: [3],
  fog: [45, 48],
  rain: [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82],
  snow: [71, 73, 75, 77, 85, 86],
  storm: [95, 96, 97, 99],
};
const KINDS = new Map(Object.entries(CODES).flatMap(([kind, codes]) => codes.map((code) => [code, kind as Kind] as const)));

const baseUrl = process.env.WEATHER_URL ?? "https://api.open-meteo.com/v1/forecast";

let latest: Weather | null = null;

export const weatherNow = () => latest;

async function ask(): Promise<Weather> {
  const { latitude, longitude, timeout_ms } = realtimeConfig.weather;
  const query = new URLSearchParams({ latitude: String(latitude), longitude: String(longitude), current: "temperature_2m,weather_code" });
  const response = await fetch(`${baseUrl}?${query}`, { signal: AbortSignal.timeout(timeout_ms) });
  if (!response.ok) throw new Error(`날씨 서버가 ${response.status}로 답했습니다.`);
  const { current } = (await response.json()) as { current?: { temperature_2m?: unknown; weather_code?: unknown } };
  const kind = KINDS.get(current?.weather_code as number);
  const degrees = current?.temperature_2m;
  if (!kind || typeof degrees !== "number") throw new Error(`날씨를 읽을 수 없습니다: ${JSON.stringify(current)}`);
  return { kind, temperature: Math.round(degrees) };
}

export function watchWeather() {
  let timer: NodeJS.Timeout | undefined;
  let stopped = false;
  let failing = false;
  const look = async () => {
    try {
      latest = await ask();
      failing = false;
    } catch (error) {
      if (!failing && !stopped) recordError("날씨를 받지 못했습니다.", error);
      failing = true;
    }
    const { refresh_ms, retry_ms } = realtimeConfig.weather;
    if (!stopped) timer = setTimeout(look, failing ? retry_ms : refresh_ms);
  };
  void look();
  return () => {
    stopped = true;
    clearTimeout(timer);
  };
}
