import type { ContestDetail, ContestKind, ContestSummary } from "@shared/types/contracts";
import { request } from "@/shared/api/request";

export type ContestFilters = {
  keyword: string;
  kind: ContestKind | "";
  devOnly: boolean;
  openOnly: boolean;
  sort: "latest" | "deadline";
  page: number;
};

export const pageSize = 20;

export function fetchContests(filters: ContestFilters) {
  const query = new URLSearchParams({
    dev_only: String(filters.devOnly),
    open_only: String(filters.openOnly),
    sort: filters.sort,
    page: String(filters.page),
    size: String(pageSize),
  });
  if (filters.keyword) query.set("keyword", filters.keyword);
  if (filters.kind) query.set("kind", filters.kind);
  return request<{ items: ContestSummary[] }>(`/api/v1/contests?${query}`);
}

export const fetchContest = (id: string) => request<ContestDetail>(`/api/v1/contests/${encodeURIComponent(id)}`);
