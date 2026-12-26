import type { Envelope } from "../../../shared/types/contracts.js";
import { realtimeConfig, secret } from "../config.js";

const baseUrl = process.env.DJANGO_INTERNAL_URL ?? "http://localhost:8000";
const apiKey = secret("INTERNAL_API_KEY");

export class DjangoError extends Error {
  constructor(
    readonly code: string,
    readonly words: string,
  ) {
    super(code);
  }
}

export async function callDjango<T>(method: "GET" | "POST" | "PUT" | "PATCH", path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${baseUrl}/internal/v1${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-Internal-Key": apiKey },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(realtimeConfig.django_timeout_ms),
  });
  const envelope = (await response.json()) as Envelope;
  if (envelope.error) throw new DjangoError(envelope.error.code, envelope.error.message);
  return envelope.data as T;
}
