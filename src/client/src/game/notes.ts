import { appVersion } from "./version";

const KEY = "guild_hall.notes";

function rank(version: string | null) {
  const [major, minor] = (version ?? "").split(".").map(Number);
  return major * 10000 + minor;
}

function recall() {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

let seen = recall();

export const hasNews = () => !(rank(seen) >= rank(appVersion));

export function seeNews() {
  if (!hasNews()) return;
  seen = appVersion;
  if (rank(recall()) >= rank(seen)) return;
  try {
    localStorage.setItem(KEY, seen);
  } catch {
    return;
  }
}
