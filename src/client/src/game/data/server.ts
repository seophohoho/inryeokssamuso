import type {
  Character,
  CharacterSave,
  ContestDetail,
  ContestSummary,
  ItemPurchaseResult,
  MyItems,
  PageMeta,
  Profile,
  StudyEndResult,
  StudySession,
} from "@shared/types/contracts";
import { ApiRequestError, request } from "@/shared/api/request";

export interface Found<T> {
  items: T[];
  total: number;
}

export interface ContestSearch {
  keyword: string;
  kind: string;
  dev_only: boolean;
  open_only: boolean;
  sort: string;
  page: number;
  size: number;
}

const call = <T>(path: string, init: RequestInit = {}) => request<T>(`/api/v1${path}`, { ...init, headers: { "X-Client-Mode": "METAVERSE" } });
const read = <T>(path: string) => call<T>(path);
const write = async <T>(method: string, path: string, value?: unknown, init: RequestInit = {}) =>
  (await call<T>(path, { ...init, method, ...(value === undefined ? {} : { body: JSON.stringify(value) }) })).data;

async function readOrNull<T>(path: string) {
  try {
    return (await read<T>(path)).data;
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 404 && error.body.code === "NOT_FOUND") return null;
    throw error;
  }
}

export async function findContests(search: ContestSearch): Promise<Found<ContestSummary>> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(search)) if (value !== "") query.set(key, String(value));
  const { data, meta } = await read<{ items: ContestSummary[] }>(`/contests?${query}`);
  return { items: data.items, total: (meta as PageMeta).total };
}

export const fetchContest = async (id: string) => (await read<ContestDetail>(`/contests/${encodeURIComponent(id)}`)).data;

export const fetchProfile = () => readOrNull<Profile>("/me/profile");
export const fetchCharacter = () => readOrNull<Character>("/me/character");
export const saveCharacter = (value: CharacterSave) => write<Character>("PUT", "/me/character", value);
export const fetchItems = async () => (await read<MyItems>("/me/items")).data;
export const buyItem = (item_key: string) => write<ItemPurchaseResult>("POST", "/me/items", { item_key });
export const startStudy = () => write<StudySession>("POST", "/me/study-sessions");
export const endStudy = (id: string, keepalive = false) => write<StudyEndResult>("PATCH", `/me/study-sessions/${id}`, { status: "ENDED" }, { keepalive });
