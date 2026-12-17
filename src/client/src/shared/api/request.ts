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

let csrfToken: string | null = null;
let refreshing: Promise<boolean> | null = null;
let sessionExpiredHandler: (() => void) | null = null;

export function onSessionExpired(handler: () => void) {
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

async function send<T>(path: string, init: RequestInit, freshCsrf?: string): Promise<{ data: T; meta: Envelope["meta"] }> {
  const method = (init.method ?? "GET").toUpperCase();
  const unsafe = unsafeMethods.has(method);
  const headers = new Headers(init.headers);
  if (!headers.has("X-Client-Mode")) headers.set("X-Client-Mode", "WEB");
  if (init.body !== undefined && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (unsafe) headers.set("X-CSRFToken", freshCsrf ?? (await currentCsrfToken()));

  const response = await fetch(`${baseUrl}${path}`, { ...init, headers, credentials: "same-origin" });
  const envelope = await parseEnvelope(response);

  if (envelope.error) {
    if (unsafe && freshCsrf === undefined && response.status === 403 && envelope.error.code === "CSRF_FAILED") {
      return send<T>(path, init, await fetchCsrfToken());
    }
    throw new ApiRequestError(response.status, envelope.error);
  }
  return { data: envelope.data as T, meta: envelope.meta };
}

function refreshSession() {
  refreshing ??= send(`${apiPrefix}/auth/tokens`, { method: "POST" })
    .then(
      () => true,
      (error: unknown) => {
        if (error instanceof ApiRequestError && error.status === 401) return false;
        throw error;
      },
    )
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<{ data: T; meta: Envelope["meta"] }> {
  try {
    return await send<T>(path, init);
  } catch (error) {
    const authRequired =
      error instanceof ApiRequestError &&
      error.status === 401 &&
      error.body.code === "AUTH_REQUIRED" &&
      !path.startsWith(`${apiPrefix}/auth/`);
    if (!authRequired) throw error;

    if (!(await refreshSession())) {
      sessionExpiredHandler?.();
      throw error;
    }
    return send<T>(path, init);
  }
}

export function jsonBody(value: unknown): RequestInit {
  return { method: "POST", body: JSON.stringify(value) };
}
