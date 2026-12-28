export type ActivityKind =
  "LOGIN" | "CONTEST_VIEW" | "POST_VIEW" | "STUDENT_VIEW" | "CONTEST_SEARCH" | "POST_SEARCH" | "STUDENT_SEARCH";
export type Uuid = string;
export type Timestamp = string;
export type PhotoUrl = string | null;
export type ParticipationStatus = "SEEKING" | "IN_TEAM" | "NOT_SEEKING";
export type CampusCode = "DAEJEON";
export type Cohort = 16 | 17;
export type ClassNo = 1 | 2 | 3 | 4 | 5 | 6;
export type MattermostUsername = string;
export type VerificationCode = string;
export type VerificationToken = string;
export type VerificationStatusValue = "PENDING" | "VERIFIED" | "EXPIRED" | "CONSUMED";
export type LoginId = string;
export type Password = string;
export type PhotoInput = string | null;
export type GuideKey = "MOVE" | "BOARD" | "STUDY";
export type DateString = string;
export type Direction = "N" | "NE" | "E" | "SE" | "S" | "SW" | "W" | "NW";
export type ContestKind = "CONTEST" | "HACKATHON" | "EVENT" | "OTHER";
export type ContestEligibility =
  "누구나" | "일반인" | "대학생" | "대학원생" | "고등학생" | "중학생" | "청소년" | "기타";
export type ContestField = "웹" | "모바일" | "AI/데이터" | "게임" | "기타";
export type ContestRegion =
  | "전국"
  | "서울"
  | "부산"
  | "대구"
  | "인천"
  | "광주"
  | "대전"
  | "울산"
  | "세종"
  | "경기"
  | "강원"
  | "충북"
  | "충남"
  | "전북"
  | "전남"
  | "경북"
  | "경남"
  | "제주";
export type GachaGrade = "COMMON" | "RARE" | "EPIC" | "LEGENDARY";
export type GachaPayment = "POINT" | "TICKET";
export type PetNickname = string | null;
export type Popularity = number;
export type VoteValue = 1 | -1;
export type GithubSyncStatus = "PENDING" | "COLLECTING" | "SUCCEEDED" | "FAILED";
export type InternalCharacter = Character & {
  nickname: string;
  active_drink: ActiveDrink;
  pet: Pet | null;
};
export type StudyEnded = StudyEndResult;
export type RecommendationKind = "TEAMMATE" | "TEAM" | "CONTEST";
export type MatchType = "EXACT" | "SIMILAR";
export type PostKind = "CONTEST" | "HACKATHON" | "PROJECT" | "OTHER";
export type PostStatus = "OPEN" | "CLOSED";
export type Recommendation = TeammateRecommendation | TeamRecommendation | ContestRecommendation;

export interface ActivityLogLine {
  id: Uuid;
  user_id: Uuid;
  kind: ActivityKind;
  mode: "WEB" | "METAVERSE";
  occurred_at: Timestamp;
  target_id: Uuid | null;
  keyword: string | null;
  result_count: number | null;
}
export interface ConversationCreate {
  title: string;
}
export interface Conversation {
  id: Uuid;
  title: string;
  updated_at: Timestamp;
}
export interface AgentMessageCreate {
  content: string;
}
export interface AgentMessage {
  id: Uuid;
  role: "USER" | "ASSISTANT" | "TOOL";
  content: string;
  tool_name: string | null;
  tool_payload: {} | null;
  created_at: Timestamp;
}
export interface AgentMessageStart {
  message_id: Uuid;
}
export interface AgentToolCall {
  tool_name: string;
  arguments: {};
}
export interface AgentToolResult {
  tool_name: string;
  recommendation_id?: Uuid;
  students?: StudentSummary[];
  roster?: StudentSummary[];
}
export interface StudentSummary {
  user_id: Uuid;
  nickname: string;
  photo_url?: PhotoUrl;
  participation_status: ParticipationStatus;
  campus: CampusCode | null;
  cohort: Cohort | null;
  class_no: ClassNo | null;
  desired_roles: string[];
  interest_domains: string[];
  technologies: Technology[];
}
export interface Technology {
  id: Uuid;
  name: string;
  aliases: string[];
}
export interface AgentDelta {
  text: string;
}
export interface AgentDone {
  message_id: Uuid;
}
export interface AgentStreamError {
  code: string;
  message: string;
}
export interface CsrfToken {
  csrf_token: string;
}
export interface CodeIssued {
  verification_token: VerificationToken;
  code: VerificationCode;
  command: string;
  expires_in: number;
  resend_after: number;
}
export interface VerificationStatusRequest {
  verification_token: VerificationToken;
}
export interface VerificationStatus {
  status: VerificationStatusValue;
  mattermost_username: MattermostUsername | null;
  expires_in: number;
}
export interface AccountCreate {
  verification_token: VerificationToken;
  login_id: LoginId;
  password: Password;
  campus?: CampusCode | null;
  cohort?: Cohort | null;
  class_no?: ClassNo | null;
  privacy_consent: true;
  photo?: PhotoInput;
}
export interface SessionCreate {
  login_id: string;
  password: string;
}
export interface AuthUser {
  user_id: Uuid;
  login_id: string;
  nickname: string | null;
}
export interface Me {
  user_id: Uuid;
  login_id: string;
  nickname: string | null;
  nickname_changes_left: number;
  nickname_change_limit: number;
  mattermost_username: string;
  is_staff: boolean;
  has_profile: boolean;
  has_character: boolean;
  needs_onboarding: boolean;
}
export interface NicknameAvailability {
  available: boolean;
}
export interface NicknameChange {
  nickname: string;
}
export interface NicknameChangeResult {
  nickname: string;
  nickname_changes_left: number;
}
export interface PasswordReset {
  verification_token: VerificationToken;
  new_password: Password;
}
export interface Withdrawal {
  password: string;
}
export interface ActiveDrink {
  drink_key: string | null;
  until: Timestamp | null;
}
export interface DrinkOrder {
  drink_key: string;
  replaces_until?: Timestamp | null;
}
export interface DrinkOrderResult {
  id: Uuid;
  drink_key: string;
  price: number;
  points: number;
  active_drink: ActiveDrink;
}
export interface Outfit {
  hair: string | null;
  hair_color: string | null;
  hat: string | null;
  glasses: string | null;
  top: string;
  bottom: string;
  shoes: string | null;
  laptop?: string;
  vehicle?: string | null;
  vehicle_color?: string | null;
  riding?: boolean;
}
export interface CharacterSave {
  avatar_key: string;
  skin_color: string;
  outfit: Outfit;
  nickname?: string;
}
export interface Character {
  avatar_key: string;
  skin_color: string;
  outfit: Outfit;
  pending_guides: GuideKey[];
  updated_at: Timestamp;
}
export interface Choices {
  post_roles: string[];
  student_roles: string[];
  interest_domains: string[];
}
export interface ErrorBody {
  code: string;
  message: string;
  fields?: {
    [k: string]: string[];
  };
}
export interface Envelope {
  data: unknown;
  error: ErrorBody | null;
  meta: {};
}
export interface PageMeta {
  page: number;
  size: number;
  total: number;
}
export interface CursorMeta {
  next_cursor: string | null;
}
export interface UserRef {
  user_id: Uuid;
  nickname: string;
}
export interface UserContact {
  user_id: Uuid;
  nickname: string;
  mattermost_username: string | null;
}
export interface ContactResult {
  notification_status: "SENT";
  receipt_status: "SENT" | "FAILED";
}
export interface ContestSummary {
  id: Uuid;
  source_title: string;
  kind: ContestKind | null;
  summary: string | null;
  organizer: string | null;
  apply_starts_on: DateString | null;
  apply_ends_on: DateString | null;
  technologies: Technology[];
  eligibility: ContestEligibility[];
  field: ContestField[];
  region: ContestRegion | null;
  source_published_at: Timestamp | null;
}
export interface ContestDetail {
  id: Uuid;
  source_title: string;
  source_url: string;
  source_category: string | null;
  source_description: string | null;
  source_published_at: Timestamp | null;
  kind: ContestKind | null;
  is_dev_related: boolean | null;
  summary: string | null;
  organizer: string | null;
  apply_starts_on: DateString | null;
  apply_ends_on: DateString | null;
  eligibility: ContestEligibility[];
  field_raw: string | null;
  field: ContestField[];
  region_raw: string | null;
  region: ContestRegion | null;
  activity_period: string | null;
  prize: string | null;
  technologies: Technology[];
}
export interface ErrorLogLine {
  occurred_at: Timestamp;
  service: "API" | "REALTIME" | "PIPELINE";
  user_id: Uuid | null;
  message: string;
  cause: string | null;
  detail: string | null;
}
export interface GachaTicketGrant {
  kind: "DAILY" | "EVENT";
  name: string;
  ticket_count: number;
}
export interface MyGacha {
  tickets: number;
  duplicate_percent: number | null;
}
export interface GachaPull {
  id: Uuid;
  draw_count: 1 | 10;
  paid_with: GachaPayment;
}
export interface GachaDraw {
  item_key: string;
  grade: GachaGrade;
  is_duplicate: boolean;
}
export interface GachaPullResult {
  id: Uuid;
  draws: GachaDraw[];
  points: number;
  tickets: number;
  duplicate_percent: number | null;
}
export interface Pet {
  pet_key: string;
  nickname: PetNickname;
}
export interface MyPets {
  items: Pet[];
  active_pet_key: string | null;
}
export interface PetRename {
  nickname: PetNickname;
}
export interface ActivePetSave {
  pet_key: string | null;
}
export interface Project {
  id: Uuid;
  title: string;
  description: string;
  role: string | null;
  url: string | null;
  started_on: DateString | null;
  ended_on: DateString | null;
}
export interface ProjectInput {
  title: string;
  description: string;
  role?: string | null;
  url?: string | null;
  started_on?: DateString | null;
  ended_on?: DateString | null;
}
export interface Profile {
  user_id: Uuid;
  photo_url: PhotoUrl;
  introduction: string | null;
  participation_status: ParticipationStatus;
  campus: CampusCode | null;
  cohort: Cohort | null;
  class_no: ClassNo | null;
  desired_roles: string[];
  interest_domains: string[];
  technologies: Technology[];
  projects: Project[];
  study_minutes: number;
  popularity: Popularity;
  updated_at: Timestamp;
}
export interface ProfileInput {
  introduction: string | null;
  participation_status: ParticipationStatus;
  campus?: CampusCode | null;
  cohort?: Cohort | null;
  class_no?: ClassNo | null;
  desired_roles: string[];
  interest_domains: string[];
  technology_ids: Uuid[];
  github?: "connect" | "disconnect";
  github_consent?: boolean;
  photo?: PhotoInput;
}
export interface ProfilePatch {
  introduction?: string | null;
  participation_status?: ParticipationStatus;
  campus?: CampusCode | null;
  cohort?: Cohort | null;
  class_no?: ClassNo | null;
  desired_roles?: string[];
  interest_domains?: string[];
  technology_ids?: Uuid[];
}
export interface OnboardingInput {
  github?: "connect";
  github_consent?: boolean;
  campus?: CampusCode | null;
  cohort?: Cohort | null;
  class_no?: ClassNo | null;
  technology_ids?: Uuid[];
  desired_roles?: string[];
  interest_domains?: string[];
}
export interface OnboardingCompletion {
  answers: OnboardingInput;
  character: CharacterSave;
}
export interface GithubRepository {
  name: string;
  description: string | null;
  primary_language: string | null;
  topics: string[];
  html_url: string;
  pushed_at: Timestamp | null;
}
export interface GithubContributionDay {
  date: DateString;
  count: number;
}
export interface GithubSummary {
  login: string;
  last_synced_at: Timestamp | null;
  total_contributions: number;
  contributions: GithubContributionDay[];
  repositories: GithubRepository[];
}
export interface GithubOauthStart {
  authorize_url: string;
}
export interface GithubOauthCallback {
  code: string;
  state: string;
}
export interface GithubAuthorization {
  login: string;
  expires_at: Timestamp;
}
export interface GithubLink {
  login: string;
  consented_at: Timestamp;
  sync_status: GithubSyncStatus;
  last_synced_at: Timestamp | null;
  repository_count: number;
  total_contributions: number;
  error_message: string | null;
}
export interface StudentDetail {
  user_id: Uuid;
  nickname: string;
  photo_url: PhotoUrl;
  mattermost_username: string | null;
  introduction: string | null;
  participation_status: ParticipationStatus;
  campus: CampusCode | null;
  cohort: Cohort | null;
  class_no: ClassNo | null;
  desired_roles: string[];
  interest_domains: string[];
  technologies: Technology[];
  projects: Project[];
  popularity: Popularity;
  github: GithubSummary | null;
}
export interface Channel {
  channel_no: number;
  room_id: string;
  user_count: number;
  capacity: number;
}
export interface ChannelList {
  items: Channel[];
}
export interface MoveReport {
  epoch: number;
  x: number;
  y: number;
  direction: Direction;
  heading: Direction;
  moving: boolean;
  run: boolean;
  sent_at: number;
}
export interface ChatSend {
  client_message_id: string;
  content: string;
}
export interface SeatTake {
  seat_id: string;
}
export interface SeatLeave {}
export interface MapTravel {
  map_key: string;
}
export interface PopularityVote {
  client_vote_id: string;
  target_id: Uuid;
  value: VoteValue;
}
export interface CharacterChanged {}
export interface TimeSyncRequest {
  client_sent: number;
}
export interface PositionRecord {
  user_id: Uuid;
  map_key: string;
  x: number;
  y: number;
  direction: Direction;
  updated_at: Timestamp;
}
export interface PositionsSaveRequest {
  positions: PositionRecord[];
}
export interface PositionsSaveResult {
  saved_count: number;
  failed: {
    user_id: Uuid;
    code: string;
  }[];
}
export interface ChatCreateRequest {
  sender_id: Uuid;
  channel_no: number;
  content: string;
  sent_at: Timestamp;
}
export interface ChatCreateResult {
  id: Uuid;
}
export interface PopularityVoteRequest {
  voter_id: Uuid;
  target_id: Uuid;
  value: VoteValue;
}
export interface PopularityVoteResult {
  popularity: Popularity;
}
export interface StudyStartRequest {
  user_id: Uuid;
}
export interface StudyEndRequest {
  status: "ENDED";
}
export interface Player {
  user_id: Uuid;
  nickname: string;
  avatar_key: string;
  skin_color: string;
  outfit: Outfit;
  x: number;
  y: number;
  direction: Direction;
  heading: Direction;
  moving: boolean;
  run: boolean;
  moved_at: number;
  epoch: number;
  drink_key: string;
  drink_until: number;
}
export interface Seat {
  user_id: Uuid;
  started_at?: Timestamp;
}
export interface WalkingPet {
  pet_key: string;
  nickname: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
  direction: Direction;
  moved_at: number;
  carried: boolean;
}
export interface MapState {
  players: {
    [k: string]: Player;
  };
  seats: {
    [k: string]: Seat;
  };
  pets: {
    [k: string]: WalkingPet;
  };
}
export interface Weather {
  kind: "clear" | "cloudy" | "overcast" | "fog" | "rain" | "snow" | "storm";
  temperature: number;
}
export interface RoomState {
  channel_no: number;
  weather?: Weather;
  maps: {
    [k: string]: MapState;
  };
}
export interface ChatMessage {
  id: Uuid;
  sender: UserRef;
  channel_no: number;
  content: string;
  sent_at: Timestamp;
}
export interface ChatFailed {
  client_message_id: string;
  code: "SAVE_FAILED" | "INVALID_CONTENT" | "TOO_FAST";
}
export interface SeatFailed {
  seat_id: string;
  code: "SEAT_TAKEN" | "INVALID_SEAT" | "TOO_FAR" | "STUDY_FAILED";
}
export interface StudyEndResult {
  id: Uuid;
  started_at: Timestamp;
  ended_at: Timestamp;
  minutes: number;
  earned_points: number;
  bonus_points: number;
  points: number;
}
export interface StudyEndFailed {
  id: Uuid;
}
export interface TravelFailed {
  map_key: string;
  code: "INVALID_MAP";
}
export interface PopularityVoted {
  client_vote_id: string;
  popularity: Popularity;
}
export interface PopularityFailed {
  client_vote_id: string;
  code: "SELF_VOTE" | "NOT_HERE" | "TOO_FAST" | "VOTE_COOLDOWN" | "VOTE_FAILED";
  message?: string;
}
export interface TimeSyncResult {
  client_sent: number;
  server_now: number;
}
export interface Position {
  map_key: string;
  x: number;
  y: number;
  direction: Direction;
}
export interface TicketClaims {
  sub: Uuid;
  nickname: string;
  avatar_key: string;
  skin_color: string;
  outfit: Outfit;
  position: Position | null;
  active_drink: ActiveDrink;
  pet: Pet | null;
  iat: number;
  exp: number;
}
export interface TicketResult {
  ticket: string;
  expires_in: number;
  gacha_tickets: GachaTicketGrant[];
}
export interface JoinOptions {
  ticket: string;
}
export interface Conditions {
  roles: string[];
  technology_ids: Uuid[];
}
export interface RecommendationRequest {
  kind: RecommendationKind;
  post_id?: Uuid | null;
  conditions?: Conditions;
  include_similar?: boolean;
  size?: number;
}
export interface Evidence {
  source_type:
    "PROFILE" | "PROFILE_PROJECT" | "GITHUB_REPOSITORY" | "GITHUB_CONTRIBUTION" | "RECRUITMENT_POST" | "CONTEST";
  source_id: Uuid;
  excerpt: string;
}
export interface TeammateItem {
  rank: number;
  match_type: MatchType;
  score: number;
  reason: string;
  evidence: Evidence[];
  student: StudentSummary;
}
export interface TeamItem {
  rank: number;
  score: number;
  reason: string;
  evidence: Evidence[];
  post: PostSummary;
}
export interface PostSummary {
  id: Uuid;
  kind: PostKind;
  title: string;
  status: PostStatus;
  roles: string[];
  technologies: Technology[];
  author: UserRef;
  contest_id: Uuid | null;
  contest_title: string | null;
  contest_url: string | null;
  external_url: string | null;
  created_at: Timestamp;
}
export interface ContestItem {
  rank: number;
  score: number;
  reason: string;
  evidence: Evidence[];
  contest: ContestSummary;
}
export interface TeammateRecommendation {
  id: Uuid;
  kind: "TEAMMATE";
  items: TeammateItem[];
  created_at: Timestamp;
}
export interface TeamRecommendation {
  id: Uuid;
  kind: "TEAM";
  items: TeamItem[];
  created_at: Timestamp;
}
export interface ContestRecommendation {
  id: Uuid;
  kind: "CONTEST";
  items: ContestItem[];
  created_at: Timestamp;
}
export interface PostDetail {
  id: Uuid;
  kind: PostKind;
  title: string;
  description: string;
  status: PostStatus;
  roles: string[];
  technologies: Technology[];
  author: UserContact;
  contest: {
    id: Uuid;
    source_title: string;
    source_url: string;
    apply_ends_on: DateString | null;
  } | null;
  external_url: string | null;
  closed_at: Timestamp | null;
  created_at: Timestamp;
  updated_at: Timestamp;
}
export interface PostInput {
  kind: PostKind;
  title: string;
  description: string;
  roles: string[];
  technology_ids: Uuid[];
  contest_id?: Uuid | null;
  external_url?: string | null;
}
export interface PostStatusPatch {
  status: PostStatus;
}
export interface PostStatusResult {
  id: Uuid;
  status: PostStatus;
  closed_at: Timestamp | null;
}
export interface MyPostSummary {
  id: Uuid;
  title: string;
  status: PostStatus;
  created_at: Timestamp;
}
export interface MyItems {
  points: number;
  item_keys: string[];
}
export interface ItemPurchase {
  item_key: string;
}
export interface ItemPurchaseResult {
  item_key: string;
  points: number;
}
export interface AffiliationsConfig {
  campuses: {
    campus_code: string;
    name: string;
  }[];
  cohorts: number[];
  classes: number[];
}
export interface ChoicesConfig {
  roles: string[];
  interest_domains: string[];
}
export interface AvatarsConfig {
  avatars: {
    avatar_key: string;
  }[];
}
export interface ItemsConfig {
  items: {
    item_key: string;
    slot: "hair" | "hat" | "glasses" | "top" | "bottom" | "shoes" | "laptop" | "vehicle" | "pet";
    avatar_keys: string[];
    price: number;
    grade: GachaGrade;
    starter?: boolean;
  }[];
}
export interface PointsConfig {
  starter_points: number;
  study_points_per_minute: number;
}
export interface GachaConfig {
  draw_price: number;
  daily_ticket_count: number;
  events: {
    event_key: string;
    name: string;
    ticket_count: number;
  }[];
  grades: {
    grade: GachaGrade;
    name: string;
    percent: number;
  }[];
}
export interface DrinksConfig {
  drinks: {
    drink_key: string;
    name: string;
    price: number;
    minutes: number;
    study_bonus_per_minute: number;
    speed_multiplier: number;
  }[];
}
export interface SeatsConfig {
  maps: {
    map_key: string;
    seat_ids: string[];
  }[];
}
export interface RealtimeConfig {
  room_name: string;
  channel_count: number;
  channel_capacity: number;
  patch_rate_ms: number;
  report_timeout_ms: number;
  report_repeat_ms: number;
  move_speed_px_per_s: number;
  run_speed_px_per_s: number;
  ride_speeds_px_per_s: {
    [k: string]: number;
  };
  ride_half_px: number;
  ride_slim_vehicles: string[];
  ride_mid_half_px: number;
  ride_mid_vehicles: string[];
  player_size_px: number;
  position_save_interval_ms: number;
  chat_max_length: number;
  chat_min_interval_ms: number;
  django_timeout_ms: number;
  reconnect_window_ms: number;
  weather: {
    place: string;
    latitude: number;
    longitude: number;
    refresh_ms: number;
    retry_ms: number;
    timeout_ms: number;
  };
  close_codes: {
    session_replaced: number;
  };
  join_error_codes: {
    invalid_ticket: number;
  };
}
export interface StudySession {
  id: Uuid;
  started_at: Timestamp;
}
export interface StudyEnd {
  status: "ENDED";
}
