import type { CsrfToken, Envelope, ErrorBody } from "@shared/types/contracts";

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";
const apiPrefix = "/api/v1";
const unsafeMethods = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiRequestError extends Error {
  constructor(
    public status: number,
    public body: ErrorBody,
  ) {
    super(body.message);
  }
}

type Refreshed = "alive" | "expired" | "replaced";

let csrfToken: string | null = null;
let refreshing: Promise<Refreshed> | null = null;
let sessionExpiredHandler: ((replaced: boolean) => void) | null = null;

export function onSessionExpired(handler: (replaced: boolean) => void) {
  sessionExpiredHandler = handler;
}

function readCookie(name: string) {
  const row = document.cookie.split("; ").find((item) => item.startsWith(`${name}=`));
  return row ? decodeURIComponent(row.slice(name.length + 1)) : null;
}

async function parseEnvelope(response: Response): Promise<Envelope> {
  try {
    return (await response.json()) as Envelope;
  } catch {
    throw new ApiRequestError(response.status, {
      code: "INVALID_RESPONSE",
      message: "서버 응답을 읽을 수 없습니다. 잠시 뒤 다시 시도해 주세요.",
    });
  }
}

async function fetchCsrfToken() {
  const response = await fetch(`${baseUrl}${apiPrefix}/auth/csrf-token`, {
    credentials: "same-origin",
    headers: { "X-Client-Mode": "WEB" },
  });
  const envelope = await parseEnvelope(response);
  if (envelope.error) throw new ApiRequestError(response.status, envelope.error);
  csrfToken = (envelope.data as CsrfToken).csrf_token;
  return csrfToken;
}

async function currentCsrfToken() {
  return readCookie("csrftoken") ?? csrfToken ?? (await fetchCsrfToken());
}

function deliver(path: string, init: RequestInit, csrf: string | null) {
  const headers = new Headers(init.headers);
  if (!headers.has("X-Client-Mode")) headers.set("X-Client-Mode", "WEB");
  if (init.body !== undefined && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (csrf !== null) headers.set("X-CSRFToken", csrf);
  return fetch(`${baseUrl}${path}`, { ...init, headers, credentials: "same-origin" });
}

async function unwrap<T>(response: Response): Promise<{ data: T; meta: Envelope["meta"] }> {
  const envelope = await parseEnvelope(response);
  if (envelope.error) throw new ApiRequestError(response.status, envelope.error);
  return { data: envelope.data as T, meta: envelope.meta };
}

async function guarded<R>(init: RequestInit, attempt: (csrf: string | null) => Promise<R>) {
  const unsafe = unsafeMethods.has((init.method ?? "GET").toUpperCase());
  try {
    return await attempt(unsafe ? await currentCsrfToken() : null);
  } catch (error) {
    if (!(unsafe && error instanceof ApiRequestError && error.status === 403 && error.body.code === "CSRF_FAILED")) throw error;
    return attempt(await fetchCsrfToken());
  }
}

function send<T>(path: string, init: RequestInit) {
  return guarded(init, async (csrf) => unwrap<T>(await deliver(path, init, csrf)));
}

function connect(path: string, init: RequestInit) {
  return guarded(init, async (csrf) => {
    const response = await deliver(path, init, csrf);
    if (response.ok && response.headers.get("Content-Type")?.startsWith("text/event-stream") && response.body) return response.body;
    await unwrap(response);
    throw new ApiRequestError(response.status, { code: "INVALID_RESPONSE", message: "서버 응답을 읽을 수 없습니다. 잠시 뒤 다시 시도해 주세요." });
  });
}

export function alone<R>(changeCookies: () => Promise<R>) {
  return navigator.locks ? navigator.locks.request("auth-refresh", changeCookies) : changeCookies();
}

function rotateTokens() {
  return alone(() => send(`${apiPrefix}/auth/tokens`, { method: "POST" }));
}

function refreshSession() {
  refreshing ??= rotateTokens()
    .then(
      (): Refreshed => "alive",
      (error: unknown): Refreshed => {
        if (error instanceof ApiRequestError && error.status === 401) return error.body.code === "SESSION_REPLACED" ? "replaced" : "expired";
        throw error;
      },
    )
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

async function withSession<R>(path: string, run: () => Promise<R>) {
  try {
    return await run();
  } catch (error) {
    const authRequired =
      error instanceof ApiRequestError &&
      error.status === 401 &&
      error.body.code === "AUTH_REQUIRED" &&
      !path.startsWith(`${apiPrefix}/auth/`);
    if (!authRequired) throw error;

    const refreshed = await refreshSession();
    if (refreshed !== "alive") {
      sessionExpiredHandler?.(refreshed === "replaced");
      throw error;
    }
    return run();
  }
}

export function request<T>(path: string, init: RequestInit = {}) {
  return withSession(path, () => send<T>(path, init));
}

function readEvent(block: string, onEvent: (name: string, data: unknown) => void) {
  let name = "message";
  const data: string[] = [];
  for (const line of block.split(/\r?\n/)) {
    if (line.startsWith("event:")) name = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
  }
  if (data.length) onEvent(name, JSON.parse(data.join("\n")));
}

export async function stream(path: string, init: RequestInit, onEvent: (name: string, data: unknown) => void) {
  const reader = (await withSession(path, () => connect(path, init))).getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) return;
      const blocks = (buffer + decoder.decode(value, { stream: true })).split(/\r?\n\r?\n/);
      buffer = blocks.pop()!;
      for (const block of blocks) readEvent(block, onEvent);
    }
  } finally {
    reader.cancel().catch(() => {});
  }
}

export function jsonBody(value: unknown): RequestInit {
  return { method: "POST", body: JSON.stringify(value) };
}
