import type { Envelope } from "../../../shared/types/contracts.js";

const baseUrl = process.env.DJANGO_INTERNAL_URL ?? "http://localhost:8000";

function internalApiKey(): string {
  const key = process.env.INTERNAL_API_KEY;
  if (!key) throw new Error("INTERNAL_API_KEY가 없습니다.");
  return key;
}

const apiKey = internalApiKey();

export async function callDjango<T>(method: "POST" | "PUT", path: string, body: unknown): Promise<T> {
  const response = await fetch(`${baseUrl}/internal/v1${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-Internal-Key": apiKey },
    body: JSON.stringify(body),
  });
  const envelope = (await response.json()) as Envelope;
  if (envelope.error) throw new Error(envelope.error.code);
  return envelope.data as T;
}
