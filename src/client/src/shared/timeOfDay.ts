const TIMES = ["sunrise", "day", "sunset", "night"] as const;

export type TimeOfDay = (typeof TIMES)[number];

export const isTimeOfDay = (value: unknown): value is TimeOfDay => TIMES.includes(value as TimeOfDay);

export function timeOfDay(): TimeOfDay {
  const hour = new Date().getHours();
  if (hour >= 5 && hour < 8) return "sunrise";
  if (hour >= 8 && hour < 17) return "day";
  if (hour >= 17 && hour < 20) return "sunset";
  return "night";
}
