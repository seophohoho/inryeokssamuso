import { ServerError } from "@colyseus/core";
import { jwtVerify } from "jose";
import type { TicketClaims } from "../../../../shared/types/contracts.js";
import { realtimeConfig, secret } from "../../config.js";

const key = new TextEncoder().encode(secret("REALTIME_TICKET_SECRET"));

export async function readTicket(ticket: unknown): Promise<TicketClaims> {
  try {
    const { payload } = await jwtVerify(String(ticket), key, { algorithms: ["HS256"], requiredClaims: ["sub", "exp"] });
    return payload as unknown as TicketClaims;
  } catch {
    throw new ServerError(realtimeConfig.join_error_codes.invalid_ticket, "invalid ticket");
  }
}
