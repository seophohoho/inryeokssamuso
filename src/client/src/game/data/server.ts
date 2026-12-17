import type {
  Character,
  CharacterSave,
  Choices,
  ContestDetail,
  ContestSummary,
  ItemPurchaseResult,
  JoinProposal,
  JoinProposalResult,
  JoinRequest,
  JoinRequestResult,
  MatchStatus,
  MyItems,
  MyPostSummary,
  PageMeta,
  ParticipationStatus,
  PostDetail,
  PostInput,
  PostStatus,
  PostSummary,
  Profile,
  StudentDetail,
  StudentSummary,
  StudyEndResult,
  StudySession,
  Technology,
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

export interface ContestRef {
  id: string;
  source_title: string;
}

export interface PostDraft {
  title: string;
  description: string;
  headcount: number;
  roles: string[];
  technology_ids: string[];
  contest: ContestRef | null;
}

export interface PostSearch {
  keyword: string;
  role: string;
  status: PostStatus;
  technology_ids: string[];
  contest: ContestRef | null;
  sort: string;
  page: number;
  size: number;
}

export interface StudentSearch {
  keyword: string;
  desired_role: string;
  participation_status: ParticipationStatus | "";
  interest_domain: string;
  technology_ids: string[];
  sort: string;
  page: number;
  size: number;
}

const LIST_LIMIT = 100;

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

async function findPage<T>(path: string, search: object): Promise<Found<T>> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(search)) if (String(value) !== "") query.set(key, String(value));
  const { data, meta } = await read<{ items: T[] }>(`${path}?${query}`);
  return { items: data.items, total: (meta as PageMeta).total };
}

export const findContests = (search: ContestSearch) => findPage<ContestSummary>("/contests", search);
export const fetchContest = async (id: string) => (await read<ContestDetail>(`/contests/${encodeURIComponent(id)}`)).data;

export const fetchProfile = () => readOrNull<Profile>("/me/profile");
export const fetchCharacter = () => readOrNull<Character>("/me/character");
export const saveCharacter = (value: CharacterSave) => write<Character>("PUT", "/me/character", value);
export const fetchItems = async () => (await read<MyItems>("/me/items")).data;
export const buyItem = (item_key: string) => write<ItemPurchaseResult>("POST", "/me/items", { item_key });
export const startStudy = () => write<StudySession>("POST", "/me/study-sessions");
export const endStudy = (id: string, keepalive = false) => write<StudyEndResult>("PATCH", `/me/study-sessions/${id}`, { status: "ENDED" }, { keepalive });

export const fetchChoices = async () => (await read<Choices>("/choices")).data;
export const fetchTechnologies = async () => (await read<Technology[]>("/technologies")).data;

export const findPosts = ({ contest, ...search }: PostSearch) => findPage<PostSummary>("/recruitment-posts", { ...search, contest_id: contest?.id ?? "" });
export const fetchPost = async (id: string) => (await read<PostDetail>(`/recruitment-posts/${id}`)).data;
export const fetchMyOpenPosts = async () => (await findPage<MyPostSummary>("/me/recruitment-posts", { status: "OPEN", size: LIST_LIMIT })).items;

const inputOf = ({ contest, ...draft }: PostDraft): PostInput => ({ ...draft, contest_id: contest?.id ?? null });

export const createPost = async (draft: PostDraft) => (await write<PostDetail>("POST", "/recruitment-posts", inputOf(draft))).id;
export const updatePost = (id: string, draft: PostDraft) => write<PostDetail>("PUT", `/recruitment-posts/${id}`, inputOf(draft));
export const setPostStatus = (id: string, status: PostStatus) => write("PATCH", `/recruitment-posts/${id}`, { status });
export const removePost = (id: string) => write("DELETE", `/recruitment-posts/${id}`);

async function matchesOf<T extends { status: MatchStatus }>(postId: string, kind: "join-requests" | "join-proposals") {
  const { items } = await findPage<T>(`/recruitment-posts/${postId}/${kind}`, { size: LIST_LIMIT });
  return items.filter(({ status }) => status !== "CANCELED");
}

export const fetchJoinRequests = (postId: string) => matchesOf<JoinRequest>(postId, "join-requests");
export const sendRequest = (postId: string, message: string) => write<JoinRequestResult>("POST", `/recruitment-posts/${postId}/join-requests`, { message });
export const cancelRequest = (id: string) => write<JoinRequestResult>("PATCH", `/join-requests/${id}`, { status: "CANCELED" });
export const answerRequest = (id: string, status: "ACCEPTED" | "REJECTED") => write<JoinRequestResult>("PATCH", `/join-requests/${id}`, { status });

export const fetchJoinProposals = (postId: string) => matchesOf<JoinProposal>(postId, "join-proposals");
export const sendProposal = async (postId: string, invitee_id: string, message: string) =>
  (await write<JoinProposalResult>("POST", `/recruitment-posts/${postId}/join-proposals`, { invitee_id, message })).join_proposal.id;
export const cancelProposal = (id: string) => write<JoinProposalResult>("PATCH", `/join-proposals/${id}`, { status: "CANCELED" });
export const answerProposal = (id: string, status: "ACCEPTED" | "REJECTED") => write<JoinProposalResult>("PATCH", `/join-proposals/${id}`, { status });

export const findStudents = (search: StudentSearch) => findPage<StudentSummary>("/students", search);
export const fetchStudent = async (id: string) => (await read<StudentDetail>(`/students/${id}`)).data;
