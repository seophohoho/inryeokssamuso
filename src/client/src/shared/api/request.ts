import type { Envelope, ErrorBody } from "@shared/types/contracts";

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";

export class ApiRequestError extends Error {
  constructor(
    public status: number,
    public body: ErrorBody,
  ) {
    super(body.message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<{ data: T; meta: Envelope["meta"] }> {
  const response = await fetch(`${baseUrl}${path}`, init);
  const envelope = (await response.json()) as Envelope;
  if (envelope.error) throw new ApiRequestError(response.status, envelope.error);
  return { data: envelope.data as T, meta: envelope.meta };
}
