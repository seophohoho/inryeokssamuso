import type {
  ActiveDrink,
  Character,
  CharacterSave,
  ChatMessage,
  Choices,
  ContactResult,
  ContestDetail,
  ContestSummary,
  DrinkOrderResult,
  GachaPull,
  GachaPullResult,
  GithubAuthorization,
  GithubLink,
  GithubOauthStart,
  GuideKey,
  ItemPurchaseResult,
  MyGacha,
  MyItems,
  MyPets,
  NicknameAvailability,
  NicknameChangeResult,
  OnboardingCompletion,
  PageMeta,
  ParticipationStatus,
  Pet,
  PostDetail,
  PostKind,
  PostStatus,
  PostSummary,
  Profile,
  ProfileInput,
  Project,
  ProjectInput,
  StudentDetail,
  StudentSummary,
  Technology,
  TicketResult,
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
  kind: PostKind | null;
  title: string;
  description: string;
  roles: string[];
  technology_ids: string[];
  contest: ContestRef | null;
  external_url: string;
}

export interface PostSearch {
  keyword: string;
  role: string;
  status: PostStatus;
  contest: ContestRef | null;
  sort: string;
  page: number;
  size: number;
}

export interface StudentSearch {
  keyword: string;
  participation_status: ParticipationStatus;
  desired_role: string;
  campus: string;
  cohort: string;
  class_no: string;
  interest_domain: string;
  technology_ids: string[];
  sort: string;
  page: number;
  size: number;
}

const call = <T>(path: string, init: RequestInit = {}) => request<T>(`/api/v1${path}`, { ...init, headers: { "X-Client-Mode": "METAVERSE" } });
const read = <T>(path: string) => call<T>(path);
const write = async <T>(method: string, path: string, value?: unknown) =>
  (await call<T>(path, { method, ...(value === undefined ? {} : { body: JSON.stringify(value) }) })).data;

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
export const saveProfile = (value: ProfileInput) => write<Profile>("PUT", "/me/profile", value);
export const setSeeking = (seeking: boolean) => write<Profile>("PATCH", "/me/profile", { participation_status: seeking ? "SEEKING" : "NOT_SEEKING" });
export const saveProject = (id: string | null, value: ProjectInput) =>
  id ? write<Project>("PUT", `/me/profile/projects/${id}`, value) : write<Project>("POST", "/me/profile/projects", value);
export const removeProject = (id: string) => write("DELETE", `/me/profile/projects/${id}`);
export const fetchGithub = () => readOrNull<GithubLink>("/me/github");
export const startGithubAuthorization = async () => (await write<GithubOauthStart>("POST", "/me/github/oauth/start")).authorize_url;
export const fetchGithubAuthorization = () => readOrNull<GithubAuthorization>("/me/github/authorization");
export const fetchCharacter = () => readOrNull<Character>("/me/character");
export const saveCharacter = (value: CharacterSave) => write<Character>("PUT", "/me/character", value);
export const finishGuide = (key: GuideKey) => write("DELETE", `/me/pending-guides/${key}`);
export const checkNickname = async (nickname: string) =>
  (await read<NicknameAvailability>(`/me/nickname-availability?${new URLSearchParams({ nickname })}`)).data.available;
export const changeNickname = (nickname: string) => write<NicknameChangeResult>("PUT", "/me/nickname", { nickname });
export const completeOnboarding = (value: OnboardingCompletion) => write<Character>("POST", "/me/onboarding/completion", value);
export const fetchItems = async () => (await read<MyItems>("/me/items")).data;
export const buyItem = (item_key: string) => write<ItemPurchaseResult>("POST", "/me/items", { item_key });
export const fetchPets = async () => (await read<MyPets>("/me/pets")).data;
export const renamePet = (pet_key: string, nickname: string | null) => write<Pet>("PATCH", `/me/pets/${pet_key}`, { nickname });
export const setActivePet = (pet_key: string | null) => write<MyPets>("PUT", "/me/active-pet", { pet_key });
export const fetchActiveDrink = async () => (await read<ActiveDrink>("/me/active-drink")).data;
export const orderDrink = (drink_key: string, replaces_until: string | null) => write<DrinkOrderResult>("POST", "/me/drink-orders", { drink_key, replaces_until });
export const fetchGacha = async () => (await read<MyGacha>("/me/gacha")).data;
export const pullGacha = (value: GachaPull) => write<GachaPullResult>("POST", "/me/gacha/pulls", value);
export const issueTicket = () => write<TicketResult>("POST", "/realtime/tickets");
export const chatHistory = async (channel_no: number) => (await read<{ items: ChatMessage[] }>(`/chat-messages?channel_no=${channel_no}&size=50`)).data.items;

export const fetchChoices = async () => (await read<Choices>("/choices")).data;
export const fetchTechnologies = async () => (await read<Technology[]>("/technologies")).data;

export const findPosts = ({ contest, ...search }: PostSearch) => findPage<PostSummary>("/recruitment-posts", { ...search, contest_id: contest?.id ?? "" });
export const fetchPost = async (id: string) => (await read<PostDetail>(`/recruitment-posts/${id}`)).data;

const inputOf = ({ contest, external_url, ...draft }: PostDraft) => ({ ...draft, contest_id: contest?.id ?? null, external_url: external_url.trim() || null });

export const createPost = async (draft: PostDraft) => (await write<PostDetail>("POST", "/recruitment-posts", inputOf(draft))).id;
export const updatePost = (id: string, draft: PostDraft) => write<PostDetail>("PUT", `/recruitment-posts/${id}`, inputOf(draft));
export const setPostStatus = (id: string, status: PostStatus) => write("PATCH", `/recruitment-posts/${id}`, { status });
export const removePost = (id: string) => write("DELETE", `/recruitment-posts/${id}`);

export const contactAuthor = (postId: string) => write<ContactResult>("POST", `/recruitment-posts/${postId}/contacts`);
export const contactStudent = (userId: string) => write<ContactResult>("POST", `/students/${userId}/contacts`);

export const findStudents = (search: StudentSearch) => findPage<StudentSummary>("/students", search);
export const fetchStudent = async (id: string) => (await read<StudentDetail>(`/students/${id}`)).data;
