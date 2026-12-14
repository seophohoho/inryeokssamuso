import { createEndpoint } from "@colyseus/core";

export const health = createEndpoint("/health", { method: "GET" }, async () => ({
  data: { status: "ok" },
  error: null,
  meta: {},
}));
