import type {
  ContestDetail,
  ContestSummary,
  JoinProposal,
  JoinRequest,
  MatchStatus,
  Me,
  ParticipationStatus,
  PostDetail,
  PostStatus,
  PostSummary,
  StudentDetail,
  StudentSummary,
  Technology,
  UserContact,
} from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { POSTS, type SamplePost } from "./samplePosts";
import { briefOf, CONTESTS, shifted } from "./sampleContests";
import { SAMPLE_TECHNOLOGIES, STUDENTS } from "./sampleStudents";
import type { ContestSearch, Found } from "./server";

export { SAMPLE_TECHNOLOGIES };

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

interface PostRow extends Omit<PostDraft, "technology_ids"> {
  id: string;
  status: PostStatus;
  author: UserContact;
  technologies: Technology[];
  joined: UserContact[];
  created_at: string;
  updated_at: string;
  closed_at: string | null;
}

interface MatchRow {
  id: string;
  post_id: string;
  status: MatchStatus;
  message: string | null;
  who: UserContact;
  created_at: string;
}

export interface ChatLine {
  who: string;
  words: string;
  mine: boolean;
}

const named = (...names: string[]): Technology[] => names.map((name) => ({ id: name, name }));

export const SAMPLE_CROWD = [12, 31, 50, 4, 0];

export const SAMPLE_CHAT: ChatLine[] = [
  { who: "vue_lee", words: "안녕하세요! 프론트 같이하실 분 찾고 있어요.", mine: false },
  { who: "figma_han", words: "게시판에 글 올려 두셨나요?", mine: false },
  { who: "vue_lee", words: "네, 팀원 모집 게시판에 있습니다.", mine: false },
];

const fail = (status: number, code: string, message: string, fields?: Record<string, string[]>): never => {
  throw new ApiRequestError(status, { code, message, ...(fields ? { fields } : {}) });
};
const words = (values: string[]) => [...new Set(values)].sort((a, b) => a.localeCompare(b, "ko"));
const knows = (item: { technologies: Technology[] }, ids: string[]) => ids.length === 0 || item.technologies.some((known) => ids.includes(known.id));
const has = (text: string, word: string) => text.toLowerCase().includes(word.toLowerCase());

function page<T>(items: T[], { page: at, size }: { page: number; size: number }): Found<T> {
  return { items: structuredClone(items.slice((at - 1) * size, at * size)), total: items.length };
}

function ranked<T>(items: T[], { keyword, sort }: { keyword: string; sort: string }, title: (item: T) => string) {
  if (sort !== "relevance" || !keyword) return items;
  return [...items].sort((a, b) => Number(has(title(b), keyword)) - Number(has(title(a), keyword)));
}

const contact = (nickname: string): UserContact => {
  const { user_id, mattermost_username } = STUDENTS.find((one) => one.nickname === nickname)!;
  return { user_id, nickname, mattermost_username };
};

const refOf = (title: string): ContestRef => {
  const { id, source_title } = CONTESTS.find((one) => one.source_title === title)!;
  return { id, source_title };
};

function rowOf([author, hours, title, headcount, roles, technologies, description, { joined, contest, closed } = {}]: SamplePost, i: number, me: UserContact) {
  const created_at = shifted(-hours / 24).toISOString();
  return post(`p${i + 1}`, author ? contact(author) : me, title, headcount, roles.split(", "), technologies.split(", "), created_at, description, {
    joined: joined ? joined.split(", ").map(contact) : [],
    contest: contest ? refOf(contest) : null,
    ...(closed ? { status: "CLOSED" as const, closed_at: shifted(-hours / 48).toISOString() } : {}),
  });
}

const post = (id: string, author: UserContact, title: string, headcount: number, roles: string[], techs: string[], created_at: string, description: string, more: Partial<PostRow> = {}): PostRow => ({
  id,
  author,
  title,
  headcount,
  roles,
  technologies: named(...techs),
  created_at,
  updated_at: created_at,
  description,
  status: "OPEN",
  contest: null,
  joined: [],
  closed_at: null,
  ...more,
});

export class SampleGuild {
  readonly me: UserContact;
  private readonly posts: PostRow[];
  private readonly requests: MatchRow[];
  private readonly proposals: MatchRow[];
  private next = 100;

  constructor({ user_id, nickname, mattermost_username }: Me) {
    this.me = { user_id, nickname, mattermost_username };
    this.posts = POSTS.map((row, i) => rowOf(row, i, this.me));
    const match = (id: string, who: UserContact, status: MatchStatus, message: string | null): MatchRow => ({ id, post_id: "p2", who, status, message, created_at: shifted(-0.1).toISOString() });
    this.requests = [
      match("r1", contact("vue_lee"), "PENDING", "화면 전환이 많은 앱을 만들어 본 적이 있습니다. 같이하고 싶습니다."),
      match("r2", contact("react_yoon"), "PENDING", null),
      match("r3", contact("figma_han"), "ACCEPTED", "디자인으로 참여합니다."),
    ];
    this.proposals = [match("s1", contact("phaser_seo"), "PENDING", "함께하실래요?")];
  }

  isMe(user: { user_id: string }) {
    return user.user_id === this.me.user_id;
  }

  async findContests(search: ContestSearch): Promise<Found<ContestSummary>> {
    const today = new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" });
    const ends = (one: ContestDetail) => ((one.apply_ends_on ?? "") < today ? "9" : "0") + one.apply_ends_on;
    const found = CONTESTS.filter((one) => !search.kind || one.kind === search.kind)
      .filter((one) => !search.dev_only || one.is_dev_related)
      .filter((one) => !search.open_only || ((one.apply_starts_on ?? "") <= today && (one.apply_ends_on ?? "") >= today))
      .filter((one) => has(`${one.source_title}\n${one.summary}`, search.keyword))
      .sort((a, b) => (search.sort === "deadline" ? ends(a).localeCompare(ends(b)) : b.source_published_at!.localeCompare(a.source_published_at!)));
    return page(found.map(briefOf), search);
  }

  async contest(id: string): Promise<ContestDetail> {
    return structuredClone(CONTESTS.find((one) => one.id === id) ?? fail(404, "NOT_FOUND", "공모전이 없습니다."));
  }

  async findPosts(search: PostSearch): Promise<Found<PostSummary>> {
    const found = this.posts
      .filter((row) => row.status === search.status)
      .filter((row) => !search.role || row.roles.includes(search.role))
      .filter((row) => !search.contest || row.contest?.id === search.contest.id)
      .filter((row) => knows(row, search.technology_ids))
      .filter((row) => has(`${row.title}\n${row.description}`, search.keyword))
      .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
    return page(ranked(found, search, (row) => row.title).map((row) => this.brief(row)), search);
  }

  async postRoles() {
    return words([...this.posts.flatMap((row) => row.roles), ...STUDENTS.flatMap((one) => one.desired_roles)]);
  }

  async post(id: string): Promise<PostDetail> {
    const row = this.find(id);
    const request = this.requests.find((one) => one.post_id === id && this.isMe(one.who) && one.status !== "CANCELED");
    const { description, author, contest, joined, closed_at, updated_at } = row;
    const { contest_id: _, ...brief } = this.brief(row);
    return structuredClone({
      ...brief,
      description,
      author,
      contest,
      closed_at,
      updated_at,
      members: [
        { ...author, joined_via: "AUTHOR" as const },
        ...joined.map((user) => ({ ...user, joined_via: "REQUEST" as const })),
      ],
      my_join_request: request ? { id: request.id, status: request.status } : null,
      my_join_proposal: null,
    });
  }

  async myOpenPosts(): Promise<PostSummary[]> {
    return this.posts.filter((row) => this.isMe(row.author) && row.status === "OPEN").map((row) => this.brief(row));
  }

  async createPost(draft: PostDraft) {
    this.check(draft);
    const now = new Date().toISOString();
    const made = post(`p${this.next++}`, this.me, "", 1, [], [], now, "", this.filled(draft));
    this.posts.push(made);
    return made.id;
  }

  async updatePost(id: string, draft: PostDraft) {
    const row = this.owned(id);
    this.check(draft, row.joined.length);
    Object.assign(row, this.filled(draft), { updated_at: new Date().toISOString() });
  }

  async setPostStatus(id: string, status: PostStatus) {
    Object.assign(this.owned(id), { status, closed_at: status === "CLOSED" ? new Date().toISOString() : null });
  }

  async removePost(id: string) {
    this.posts.splice(this.posts.indexOf(this.owned(id)), 1);
  }

  async sendRequest(id: string, message: string) {
    const row = this.find(id);
    if (this.isMe(row.author)) fail(409, "OWN_POST", "내 모집글에는 요청할 수 없습니다.");
    if (row.status === "CLOSED") fail(409, "POST_CLOSED", "마감된 모집글입니다.");
    if (this.requests.some((one) => one.post_id === id && this.isMe(one.who) && one.status === "PENDING")) fail(409, "DUPLICATE_REQUEST", "이미 대기 중인 요청이 있습니다.");
    this.requests.push(this.match(id, this.me, message));
  }

  async cancelRequest(id: string) {
    this.settle(this.requests, id).status = "CANCELED";
  }

  async answerRequest(id: string, status: "ACCEPTED" | "REJECTED") {
    const request = this.settle(this.requests, id);
    const row = this.owned(request.post_id);
    if (status === "ACCEPTED") {
      if (row.status === "CLOSED") fail(409, "POST_CLOSED", "마감된 모집글입니다.");
      if (row.joined.length >= row.headcount) fail(409, "POST_FULL", "모집 인원이 가득 찼습니다.");
      row.joined.push(request.who);
    }
    request.status = status;
  }

  async requestsOf(id: string): Promise<JoinRequest[]> {
    const row = this.owned(id);
    return this.matchesOf(this.requests, row).map(({ who, ...rest }) => ({ ...rest, applicant: who }));
  }

  async proposalsOf(id: string): Promise<JoinProposal[]> {
    const row = this.owned(id);
    return this.matchesOf(this.proposals, row).map(({ who, ...rest }) => ({ ...rest, invitee: who }));
  }

  async sendProposal(postId: string, userId: string, message: string) {
    const row = this.owned(postId);
    const { nickname, mattermost_username } = await this.student(userId);
    if (row.status === "CLOSED") fail(409, "POST_CLOSED", "마감된 모집글입니다.");
    if (row.joined.some((user) => user.user_id === userId)) fail(409, "ALREADY_MEMBER", "이미 팀원입니다.");
    if (this.proposals.some((one) => one.post_id === postId && one.who.user_id === userId && one.status === "PENDING")) {
      fail(409, "DUPLICATE_PROPOSAL", "이 모집글로 이미 제안했습니다. 답을 기다리는 중입니다.");
    }
    const made = this.match(postId, { user_id: userId, nickname, mattermost_username }, message);
    this.proposals.push(made);
    return made.id;
  }

  async cancelProposal(id: string) {
    this.settle(this.proposals, id).status = "CANCELED";
  }

  async findStudents(search: StudentSearch): Promise<Found<StudentSummary>> {
    const found = STUDENTS.filter((one) => !search.participation_status || one.participation_status === search.participation_status)
      .filter((one) => !search.desired_role || one.desired_roles.includes(search.desired_role))
      .filter((one) => !search.interest_domain || one.interest_domains.includes(search.interest_domain))
      .filter((one) => knows(one, search.technology_ids))
      .filter((one) => has([one.nickname, one.introduction ?? "", ...one.projects.map((work) => work.title)].join("\n"), search.keyword));
    return page<StudentSummary>(ranked(found, search, (one) => one.nickname), search);
  }

  async studentWords() {
    return { roles: words(STUDENTS.flatMap((one) => one.desired_roles)), domains: words(STUDENTS.flatMap((one) => one.interest_domains)) };
  }

  async student(id: string): Promise<StudentDetail> {
    return structuredClone(STUDENTS.find((one) => one.user_id === id) ?? fail(404, "NOT_FOUND", "교육생이 없습니다."));
  }

  private find(id: string) {
    return this.posts.find((row) => row.id === id) ?? fail(404, "NOT_FOUND", "모집글이 없습니다.");
  }

  private owned(id: string) {
    const row = this.find(id);
    return this.isMe(row.author) ? row : fail(403, "FORBIDDEN", "작성자만 할 수 있습니다.");
  }

  private settle(rows: MatchRow[], id: string) {
    const row = rows.find((one) => one.id === id) ?? fail(404, "NOT_FOUND", "요청이 없습니다.");
    return row.status === "PENDING" ? row : fail(409, "ALREADY_RESPONDED", "이미 답을 받은 요청입니다.");
  }

  private match(post_id: string, who: UserContact, message: string): MatchRow {
    return { id: `m${this.next++}`, post_id, who, status: "PENDING", message: message.trim() || null, created_at: new Date().toISOString() };
  }

  private matchesOf(rows: MatchRow[], row: PostRow) {
    const ref = { id: row.id, title: row.title, status: row.status, is_deleted: false };
    return rows
      .filter((one) => one.post_id === row.id && one.status !== "CANCELED")
      .map(({ post_id: _, ...rest }) => structuredClone({ ...rest, post: ref, responded_at: null }));
  }

  private brief(row: PostRow): PostSummary {
    const { id, title, status, headcount, joined, roles, technologies, author, contest, created_at } = row;
    return {
      id,
      title,
      status,
      headcount,
      accepted_count: joined.length,
      roles,
      technologies,
      author: { user_id: author.user_id, nickname: author.nickname },
      contest_id: contest?.id ?? null,
      contest_title: contest?.source_title ?? null,
      created_at,
    };
  }

  private check({ title, headcount }: PostDraft, accepted = 0) {
    const fields: Record<string, string[]> = {};
    if (!title.trim()) fields.title = ["제목을 적어 주세요."];
    else if (title.length > 100) fields.title = ["제목은 100자까지 적을 수 있습니다."];
    if (headcount < accepted) fields.headcount = [`이미 ${accepted}명을 수락했습니다. 그보다 적게 줄일 수 없습니다.`];
    if (Object.keys(fields).length) fail(400, "VALIDATION_ERROR", "빠진 곳이 있습니다.", fields);
  }

  private filled({ title, description, headcount, roles, technology_ids, contest }: PostDraft) {
    return {
      title: title.trim(),
      description: description.trim(),
      headcount,
      roles: [...roles],
      technologies: SAMPLE_TECHNOLOGIES.filter(({ id }) => technology_ids.includes(id)),
      contest,
    };
  }
}
