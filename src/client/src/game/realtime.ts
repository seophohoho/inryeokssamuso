import raw from "@shared/config/realtime.json";

const NAMES = ["channel_count", "patch_rate_ms", "report_repeat_ms", "move_speed_px_per_s", "run_speed_px_per_s", "ride_speeds_px_per_s", "ride_half_px", "ride_slim_vehicles", "ride_mid_half_px", "ride_mid_vehicles", "chat_max_length", "django_timeout_ms", "reconnect_window_ms", "weather"] as const;
const picked = Object.fromEntries(NAMES.map((name) => [name, raw[name]])) as Pick<typeof raw, (typeof NAMES)[number]>;

export const realtime = {
  ...picked,
  session_replaced: raw.close_codes?.session_replaced,
  invalid_ticket: raw.join_error_codes?.invalid_ticket,
};

export const sizes = (foot: number) => ({ foot, ride: realtime.ride_half_px, slim: realtime.ride_slim_vehicles, mid: realtime.ride_mid_half_px, mids: realtime.ride_mid_vehicles });

export const missing = Object.entries(realtime).flatMap(([name, value]) => (value === undefined ? [name] : []));
