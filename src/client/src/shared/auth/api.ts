import type { Me } from "@shared/types/contracts";
import { request } from "@/shared/api/request";

export const fetchMe = () => request<Me>("/api/v1/me");

export const deleteSession = () => request<null>("/api/v1/auth/sessions/current", { method: "DELETE" });
