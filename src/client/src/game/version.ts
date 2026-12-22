import { version as packageVersion } from "../../package.json";

export const appVersion = (import.meta.env.VITE_APP_VERSION?.trim() || packageVersion).replace(/^v/, "");
