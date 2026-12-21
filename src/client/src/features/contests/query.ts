import type { LocationQuery, LocationQueryRaw } from "vue-router";
import type { ContestFilters } from "./api";
import { kindLabels } from "./format";

const first = (value: LocationQuery[string]) => (Array.isArray(value) ? value[0] : value) ?? "";

export function readFilters(query: LocationQuery): ContestFilters {
  const kind = first(query.kind);
  const page = Number(first(query.page));
  return {
    keyword: first(query.keyword).slice(0, 100),
    kind: Object.hasOwn(kindLabels, kind) ? (kind as ContestFilters["kind"]) : "",
    devOnly: first(query.dev_only) !== "false",
    openOnly: first(query.open_only) === "true",
    sort: first(query.sort) === "deadline" ? "deadline" : "latest",
    page: Number.isInteger(page) && page > 1 ? page : 1,
  };
}

export function toQuery(filters: ContestFilters): LocationQueryRaw {
  const query: LocationQueryRaw = {};
  if (filters.keyword) query.keyword = filters.keyword;
  if (filters.kind) query.kind = filters.kind;
  if (!filters.devOnly) query.dev_only = "false";
  if (filters.openOnly) query.open_only = "true";
  if (filters.sort !== "latest") query.sort = filters.sort;
  if (filters.page > 1) query.page = String(filters.page);
  return query;
}
