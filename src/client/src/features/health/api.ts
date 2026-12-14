import { request } from "@/shared/api/request";

export const fetchHealth = () => request<{ status: string; database: string }>("/api/v1/health");
