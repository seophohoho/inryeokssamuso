# API 명세

[JSON Schema](../src/shared/schemas)

## REST 규칙

| 항목 | 규칙 |
|---|---|
| 주소 | 화면 `/api/v1`, 내부 `/internal/v1` (외부 차단) |
| 메서드 | `GET` 조회, `POST` 생성, `PUT`·`PATCH` 수정, `DELETE` 삭제 |
| 형식 | JSON, `snake_case`, UUID, ISO 8601. Agent 메시지는 스트리밍, 프로필 사진은 WebP |
| 응답 봉투 | `data`, `error`, `meta` |
| 상태 코드 | 200, 201, 400, 401, 403, 404, 409, 429, 503 |
| 공통 오류 | 400 `VALIDATION_ERROR` (`fields`에 칸별 이유), 401 `AUTH_REQUIRED`, 403 `CSRF_FAILED`, 404 `NOT_FOUND` |
| 결과 없음 | 목록 `200` + 빈 배열, 단건 `404` |
| 인증 | `HttpOnly` 쿠키 JWT(5분) + 재발급 토큰(14일), 변경 요청은 `X-CSRFToken` |
| 페이지 | `page`·`size` (기본 20, 최대 100), 채팅·Agent 메시지는 cursor(`before`·`size`, 기본 50) |
| 최신성 | PostgreSQL 즉시, Elasticsearch 약 1분, GitHub 매일 03:00 |
| 활동 로그 | `X-Client-Mode` 헤더: `WEB`(기본), `METAVERSE` |

## 표기

| 표기 | 뜻 |
|---|---|
| 주소 | 앞의 `/api/v1` 생략 |
| `*` | 필수 |
| `:int` | 타입. 없으면 문자열 |
| **굵은 이름** | [응답 객체](#응답-객체) |
| 오류 | 공통 오류 생략 |

## 1. 인증·계정 (M01)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| CSRF 토큰<br>`GET /auth/csrf-token` | X | | 200 `csrf_token` | |
| 가입 코드<br>`POST /auth/signup-codes` | X | | 201 **Code** | 503 `MATTERMOST_UNAVAILABLE` `SERVICE_UNAVAILABLE` |
| 인증 상태<br>`POST /auth/verification-status` | X | `verification_token*` | 200 `status` `mattermost_username` `expires_in:int` | 400 `INVALID_VERIFICATION` |
| 가입<br>`POST /auth/accounts` | X | `verification_token*` `login_id*` `password*` `privacy_consent*:true` `campus` `cohort:int` `class_no:int` `photo:base64` | 201 **UserSummary** + 쿠키 | 400 `INVALID_VERIFICATION` `VERIFICATION_PENDING` `CODE_EXPIRED`<br>409 `LOGIN_ID_TAKEN` `ALREADY_REGISTERED` |
| 로그인<br>`POST /auth/sessions`<br>그 계정의 앞선 로그인을 끝낸다 | X | `login_id*` `password*` | 200 **UserSummary** + 쿠키 | 401 `INVALID_CREDENTIALS`<br>429 `TOO_MANY_ATTEMPTS` |
| 토큰 재발급<br>`POST /auth/tokens` | 쿠키 | | 200 + 쿠키 | 401 `REFRESH_INVALID` `SESSION_REPLACED`(다른 곳에서 로그인함) |
| 로그아웃<br>`DELETE /auth/sessions/current` | X | | 200 | |
| 재설정 코드<br>`POST /auth/password-reset-codes` | X | | 201 **Code** | 503 `MATTERMOST_UNAVAILABLE` `SERVICE_UNAVAILABLE` |
| 비밀번호 재설정<br>`POST /auth/password-resets` | X | `verification_token*` `new_password*` | 200 | 400 `INVALID_VERIFICATION` `VERIFICATION_PENDING` `CODE_EXPIRED` `ACCOUNT_NOT_FOUND` |
| 슬래시 커맨드<br>`POST /auth/mattermost/slash` | 토큰 | form `token*` `user_name*` `user_id` `text` | 200 `response_type` `text` (봉투 없음) | 403 `FORBIDDEN`<br>503 `MATTERMOST_UNAVAILABLE` |
| 내 정보<br>`GET /me` | O | | 200 **Me** | |
| 닉네임 확인<br>`GET /me/nickname-availability` | O | `nickname*` | 200 `available:bool` | |
| 닉네임 변경<br>`PUT /me/nickname` | O | `nickname*` | 200 `nickname` `nickname_changes_left:int` | 409 `NICKNAME_TAKEN` `NICKNAME_CHANGES_USED_UP` |
| 탈퇴<br>`DELETE /me` | O | `password*` | 200 | 400 `INVALID_CREDENTIALS` |

## 2. 프로필 (M02, M03, C07)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 내 프로필<br>`GET /me/profile` | O | | 200 **Profile** | 404 |
| 프로필 저장<br>`PUT /me/profile` | O | `introduction*` `participation_status*` `desired_roles*:[]` `interest_domains*:[]` `technology_ids*:[]` `campus` `cohort:int` `class_no:int` `photo:base64` `github` `github_consent:bool` | 200 **Profile** | 400 `GITHUB_AUTHORIZATION_REQUIRED`<br>409 `GITHUB_ALREADY_LINKED` |
| 일부 수정<br>`PATCH /me/profile` | O | `introduction` `participation_status` `desired_roles:[]` `interest_domains:[]` `technology_ids:[]` `campus` `cohort:int` `class_no:int` | 200 **Profile** | 404 |
| 온보딩 답 저장<br>`PUT /me/onboarding` | O | `campus` `cohort:int` `class_no:int` `desired_roles:[]` `interest_domains:[]` `technology_ids:[]` `github` `github_consent:bool` | 200 **Profile** | 400 `GITHUB_AUTHORIZATION_REQUIRED`<br>404<br>409 `GITHUB_ALREADY_LINKED` |
| 온보딩 완료<br>`POST /me/onboarding/completion` | O | `answers*` (온보딩 답) `character*` (캐릭터 저장) | 200 **Character** | 온보딩 답, 캐릭터 저장과 같음 |
| 프로젝트 추가<br>`POST /me/profile/projects` | O | `title*` `description*` `role` `url` `started_on:date` `ended_on:date` | 201 **Project** | 404 |
| 프로젝트 수정<br>`PUT /me/profile/projects/{project_id}` | O | 추가와 같음 | 200 **Project** | 404 |
| 프로젝트 삭제<br>`DELETE /me/profile/projects/{project_id}` | O | | 200 | 404 |
| 프로필 사진<br>`GET /profile-photos/{photo_key}` | O | | 200 `image/webp` | 404 |
| 기술 목록<br>`GET /technologies` | O | | 200 **Technology**`[]` | |
| 직무·분야 목록<br>`GET /choices` | O | | 200 `post_roles:[]` `student_roles:[]` `interest_domains:[]` | |

| `PUT /me/profile`에서 뺀 값 | 결과 |
|---|---|
| `campus` `cohort` `class_no` | `null`로 저장 |
| `photo` | 유지. `null`이면 삭제 |
| `github` | 유지 |

## 3. 교육생 (M06)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 교육생 목록<br>`GET /students` | O | `keyword` `technology_ids` (쉼표) `participation_status` `desired_role` `interest_domain` `campus` `cohort:int` `class_no:int` `sort` `page:int` `size:int` | 200 **StudentSummary**`[]` | |
| 교육생 상세<br>`GET /students/{user_id}` | O | | 200 **Student** | 404 |

## 4. 모집글·연락 (M04, M05, M07, M12)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 모집글 목록<br>`GET /recruitment-posts` | O | `keyword` `technology_ids` (쉼표) `role` `status` `contest_id` `sort` `page:int` `size:int` | 200 **PostSummary**`[]` | |
| 모집글 작성<br>`POST /recruitment-posts` | O | `kind*` `title*` `description*` `roles*:[]` `technology_ids*:[]` `contest_id` `external_url` | 201 **Post** | 404<br>409 `CONTEST_CLOSED` |
| 모집글 상세<br>`GET /recruitment-posts/{post_id}` | O | | 200 **Post** | 404 |
| 모집글 수정 (작성자)<br>`PUT /recruitment-posts/{post_id}` | O | 작성과 같음 | 200 **Post** | 403 `FORBIDDEN`<br>404<br>409 `CONTEST_CLOSED` |
| 마감·다시 열기 (작성자)<br>`PATCH /recruitment-posts/{post_id}` | O | `status*` | 200 `id` `status` `closed_at` | 403 `FORBIDDEN`<br>404<br>409 `CONTEST_CLOSED` |
| 모집글 삭제 (작성자)<br>`DELETE /recruitment-posts/{post_id}` | O | | 200 | 403 `FORBIDDEN`<br>404 |
| 내 모집글<br>`GET /me/recruitment-posts` | O | `status` `page:int` `size:int` | 200 `id` `title` `status` `created_at` 목록 | |
| 작성자에게 연락<br>`POST /recruitment-posts/{post_id}/contacts` | O | | 201 `notification_status` `receipt_status` | 400 `OWN_POST`<br>404<br>409 `POST_CLOSED` `ALREADY_CONTACTED`<br>503 `MATTERMOST_UNAVAILABLE` |
| 교육생에게 연락<br>`POST /students/{user_id}/contacts` | O | | 201 `notification_status` `receipt_status` | 400 `OWN_PROFILE`<br>404<br>409 `NOT_SEEKING` `ALREADY_CONTACTED`<br>503 `MATTERMOST_UNAVAILABLE` |

| `kind` | `contest_id`, `external_url` |
|---|---|
| `CONTEST` `HACKATHON` | 둘 중 하나 필수 |
| `PROJECT` `OTHER` | 둘 다 `null` |

## 5. 공모전 (M11)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 공모전 목록<br>`GET /contests` | O | `keyword` `kind` `technology_ids` (쉼표) `eligibility` `field` `region` `dev_only:bool` (기본 true) `open_only:bool` `sort` `page:int` `size:int` | 200 **ContestSummary**`[]` | |
| 공모전 상세<br>`GET /contests/{contest_id}` | O | | 200 **Contest** | 404 |

## 6. GitHub 연동 (M10)

`oauth/start` → GitHub 승인 → `oauth/callback` → 프로필·온보딩 저장(`github: "connect"`)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 인증 시작<br>`POST /me/github/oauth/start` | O | | 200 `authorize_url` | 503 `GITHUB_UNAVAILABLE` |
| 인증 확인<br>`POST /me/github/oauth/callback` | O | `code*` `state*` | 200 `login` `expires_at` | 400 `GITHUB_AUTHORIZATION_REQUIRED`<br>409 `GITHUB_ALREADY_LINKED`<br>503 `GITHUB_UNAVAILABLE` |
| 대기 중인 인증<br>`GET /me/github/authorization` | O | | 200 `login` `expires_at` | 404 |
| 연동 상태<br>`GET /me/github` | O | | 200 **GithubLink** | 404 |
| 연동 해제<br>`DELETE /me/github` | O | | 200 | 404 |

## 7. AI 추천·Agent (M13, M14, S07, S08)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 추천<br>`POST /recommendations` | O | `kind*` `conditions` (`roles:[]` `technology_ids:[]`, `TEAMMATE`는 필수) `post_id` `include_similar:bool` `size:int` (기본 5, 최대 20) | 201 **Recommendation** | 403 `FORBIDDEN`<br>404<br>503 `AI_UNAVAILABLE` `SEARCH_UNAVAILABLE` |
| 추천 다시 보기<br>`GET /recommendations/{recommendation_id}` | O | | 200 **Recommendation** | 404<br>503 `SEARCH_UNAVAILABLE` |
| 대화 목록<br>`GET /agent/conversations` | O | `page:int` `size:int` | 200 **Conversation**`[]` | |
| 대화 만들기<br>`POST /agent/conversations` | O | `title*` | 201 **Conversation** | |
| 대화 삭제<br>`DELETE /agent/conversations/{conversation_id}` | O | | 200 | 404 |
| 메시지 목록<br>`GET /agent/conversations/{conversation_id}/messages` | O | `size:int` `before` | 200 **Message**`[]` | 404 |
| 메시지 보내기<br>`POST /agent/conversations/{conversation_id}/messages` | O | `content*` | 200 `text/event-stream` | 404<br>429 `TOO_MANY_REQUESTS` (1분 10건, 하루 200건)<br>503 `AI_UNAVAILABLE` |

| 스트림 이벤트 | 값 |
|---|---|
| `message_start` | `message_id` |
| `tool_call` | `tool_name` `arguments` |
| `tool_result` | `tool_name` `recommendation_id` `roster:[]` `students:[]` |
| `delta` | `text` |
| `done` | `message_id` |
| `error` | `code` `message` |

## 8. 게임 (M18, M19, M20, M21, S06, C04, C05, C06, C07)

입장권 → 채널 목록 → 룸 입장. [실시간 메시지](../src/shared/README.md#실시간-메시지)

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 입장권<br>`POST /realtime/tickets` | O | | 201 `ticket` `expires_in:int` `gacha_tickets:[]` | 409 `CHARACTER_REQUIRED` `NICKNAME_REQUIRED` |
| 채널 목록 (Colyseus)<br>`GET /realtime/channels` (`/api/v1` 없음) | X | | 200 `channel_no:int` `room_id` `user_count:int` `capacity:int` 목록 | |
| 채팅 기록<br>`GET /chat-messages` | O | `channel_no*:int` `size:int` `before:datetime` | 200 **ChatMessage**`[]` | |
| 내 캐릭터<br>`GET /me/character` | O | | 200 **Character** | 404 |
| 캐릭터 저장<br>`PUT /me/character` | O | `avatar_key*` `skin_color*` `outfit*:Outfit` `nickname` (처음 만들 때와 닉네임이 없을 때만, 필수) | 200 **Character** | 400 `UNKNOWN_AVATAR` `UNKNOWN_ITEM` `NICKNAME_REQUIRED`<br>409 `ITEM_NOT_OWNED` `NICKNAME_TAKEN` `NICKNAME_LOCKED` `AVATAR_LOCKED` |
| 튜토리얼 닫기<br>`DELETE /me/pending-guides/{guide_key}` | O | | 200 | 400 `UNKNOWN_GUIDE`<br>404 |
| 포인트·가진 상품<br>`GET /me/items` | O | | 200 `points:int` `item_keys:[]` | |
| 상품 구매<br>`POST /me/items` | O | `item_key*` | 201 `item_key` `points:int` | 400 `UNKNOWN_ITEM`<br>409 `ALREADY_OWNED` `NOT_ENOUGH_POINTS` |
| 내 펫<br>`GET /me/pets` | O | | 200 **MyPets** | |
| 펫 이름 짓기<br>`PATCH /me/pets/{pet_key}` | O | `nickname*` (최대 30자, null이면 이름을 지움) | 200 **Pet** | 404 |
| 펫 데리고 나가기<br>`PUT /me/active-pet` | O | `pet_key*` (null이면 집에 두기) | 200 **MyPets** | 409 `PET_NOT_OWNED` `CHARACTER_REQUIRED` |
| 음료 주문<br>`POST /me/drink-orders` | O | `drink_key*` `replaces_until:datetime` (다른 음료를 버리고 바꿀 때, 버릴 음료의 `until`) | 201 `id` `drink_key` `price:int` `points:int` `active_drink:ActiveDrink` | 400 `UNKNOWN_DRINK`<br>409 `NOT_ENOUGH_POINTS` `OTHER_DRINK_ACTIVE` |
| 마신 음료<br>`GET /me/active-drink` | O | | 200 **ActiveDrink** (`drink_key` `until:datetime`, 효과가 남은 음료가 없으면 둘 다 null) | |
| 뽑기 정보<br>`GET /me/gacha` | O | | 200 `tickets:int` `duplicate_percent:float` | |
| 뽑기<br>`POST /me/gacha/pulls` | O | `id*:uuid` (재시도 때 같은 값) `draw_count*:int` `paid_with*` | 201 `id` `draws:[]` (`item_key` `grade` `is_duplicate:bool`) `points:int` `tickets:int` `duplicate_percent:float` | 409 `NOT_ENOUGH_POINTS` `NOT_ENOUGH_TICKETS` `PULL_ID_TAKEN` `CHARACTER_REQUIRED` |

## 9. 상태 확인

| API | 인증 | 요청 | 응답 | 오류 |
|---|:-:|---|---|---|
| 상태 확인<br>`GET /health` | X | | 200 `status` `database` | 503 `DATABASE_UNAVAILABLE` |

## 10. 내부 API

Colyseus → Django. 주소 `/internal/v1`, 인증 `X-Internal-Key`(실패 시 401 `INTERNAL_AUTH_FAILED`)

| API | 요청 | 응답 | 오류 |
|---|---|---|---|
| 위치 저장<br>`PUT /positions` | `positions*:[]` (`user_id*` `map_key*` `x*:float` `y*:float` `direction*` `updated_at*:datetime`) | 200 `saved_count:int` `failed:[]` | |
| 캐릭터 조회<br>`GET /characters/{user_id}` | | 200 **Character**, `nickname` `active_drink:ActiveDrink` `pet:Pet` (없으면 null) | 404 |
| 채팅 저장<br>`POST /chat-messages` | `sender_id*` `channel_no*:int` `content*` `sent_at*:datetime` | 201 `id` | 404 |
| 인기도 올리기·내리기<br>`POST /popularity-votes` | `voter_id*` `target_id*` `value*:int` (`1`, `-1`) | 201 `popularity:int` | 400 `SELF_VOTE`<br>404<br>409 `VOTE_COOLDOWN` (누른 지 30분이 안 됨) |
| 공부 시작<br>`POST /study-sessions` | `user_id*` | 201 `id` `started_at` | 404<br>409 `STUDY_ALREADY_STARTED` |
| 공부 종료<br>`PATCH /study-sessions/{session_id}` | `status*` | 200 `id` `started_at` `ended_at` `minutes:int` `earned_points:int` (보너스 포함) `bonus_points:int` `points:int` | 404<br>409 `STUDY_ALREADY_ENDED` |

## API별 조회 데이터

| API | 읽고 쓰는 데이터 | 값을 만드는 작업 |
|---|---|---|
| `POST /auth/signup-codes`<br>`POST /auth/password-reset-codes`<br>`POST /auth/verification-status` | `mattermost_verifications` | 코드 발급 |
| `POST /auth/mattermost/slash` | `mattermost_verifications` `users` | Mattermost 슬래시 커맨드 |
| `POST /auth/accounts` | `mattermost_verifications` `users` `profiles` `refresh_tokens` | 입력 |
| `POST /auth/sessions`<br>`POST /auth/tokens`<br>`DELETE /auth/sessions/current` | `users` `refresh_tokens` | 입력 |
| `POST /auth/password-resets` | `mattermost_verifications` `users` `refresh_tokens` | 입력 |
| `GET /me` | `users` `profiles` `characters` | 입력 |
| `GET /me/nickname-availability` | `users` | 입력 |
| `PUT /me/nickname` | `users` `profiles` `recruitment_posts` | 입력 |
| `DELETE /me` | `users` `refresh_tokens` `profiles` `github_accounts` `github_authorizations` `github_repositories` `recruitment_posts` | 입력 |
| `GET /me/profile`<br>`PUT /me/profile`<br>`PATCH /me/profile`<br>`PUT /me/onboarding` | `profiles` `profile_projects` `profile_technologies` `popularity_votes` `github_accounts` `github_authorizations` | 입력. `study_minutes`는 공부 종료 때 더함. `popularity`는 `popularity_votes`의 합 |
| `POST /me/onboarding/completion` | 위와 같음, `characters` `users` `point_transactions` | 입력 |
| `POST /me/profile/projects`<br>`PUT /me/profile/projects/{project_id}`<br>`DELETE /me/profile/projects/{project_id}` | `profiles` `profile_projects` | 입력 |
| `GET /profile-photos/{photo_key}` | `profiles`, 사진 파일 | 프로필 저장 |
| `GET /technologies` | `technologies` `technology_aliases` | 초기 데이터 |
| `GET /choices` | `profiles` `recruitment_posts` | 입력 |
| `GET /students` | `users` `profiles` `profile_projects` `profile_technologies` | 입력 |
| `GET /students/{user_id}` | 위와 같음, `popularity_votes` `github_accounts` `github_repositories` `github_daily_contributions` | `github_collection` (매일 03:00, 연동 직후) |
| `GET /recruitment-posts`<br>`GET /recruitment-posts/{post_id}`<br>`GET /me/recruitment-posts`<br>`POST /recruitment-posts`<br>`PUT /recruitment-posts/{post_id}`<br>`PATCH /recruitment-posts/{post_id}`<br>`DELETE /recruitment-posts/{post_id}` | `recruitment_posts` `recruitment_post_technologies` `contests` `users` | 입력 |
| `POST /recruitment-posts/{post_id}/contacts` | `recruitment_posts` `users` `notification_logs`, Mattermost | 즉시 발송 |
| `POST /students/{user_id}/contacts` | `profiles` `users` `notification_logs`, Mattermost | 즉시 발송 |
| `GET /contests`<br>`GET /contests/{contest_id}` | `contests` `contest_technologies` | `contest_rss_collection` (6시간) |
| `POST /me/github/oauth/start`<br>`POST /me/github/oauth/callback`<br>`GET /me/github/authorization` | `github_authorizations` `github_accounts`, GitHub | GitHub 승인 |
| `GET /me/github` | `github_accounts` `github_repositories` `github_daily_contributions` `collection_runs` | `github_collection` |
| `DELETE /me/github` | `github_accounts` `github_authorizations` `github_repositories` `profiles` | 입력 |
| `POST /recommendations` | ES `students` `recruitment_posts` `contests`<br>`profiles` `profile_projects` `profile_technologies` `recruitment_posts` `recommendation_requests` `recommendation_items`, AI API | `student_index_sync` `recruitment_post_index_sync` `contest_index_sync` (1분) |
| `GET /recommendations/{recommendation_id}` | `recommendation_requests` `recommendation_items`, ES | 추천 |
| `GET /agent/conversations`<br>`POST /agent/conversations`<br>`DELETE /agent/conversations/{conversation_id}`<br>`GET /agent/conversations/{conversation_id}/messages` | `agent_conversations` `agent_messages` | 입력 |
| `POST /agent/conversations/{conversation_id}/messages` | `agent_conversations` `agent_messages`, ES `students` `contests`, 추천과 같음 | 추천과 같음 |
| `POST /realtime/tickets` | `characters` `character_positions` `gacha_ticket_grants` `drink_orders` `pets` | 입장할 때 티켓 지급 |
| `GET /realtime/channels` | Colyseus 메모리 | 실시간 |
| `GET /chat-messages` | `chat_messages` `users` | `POST /chat-messages` (내부) |
| `GET /me/character`<br>`DELETE /me/pending-guides/{guide_key}` | `characters` | 입력 |
| `PUT /me/character` | `characters` `users` `point_transactions` | 입력 |
| `GET /me/items`<br>`POST /me/items` | `point_transactions`, 펫을 사면 `pets` | 공부 종료 때 적립 |
| `GET /me/pets`<br>`PUT /me/active-pet` | `pets` `characters` | 상품 구매, 뽑기 |
| `PATCH /me/pets/{pet_key}` | `pets` | 입력 |
| `POST /me/drink-orders` | `drink_orders` `point_transactions` | 입력 |
| `GET /me/active-drink` | `drink_orders` | 음료 주문 |
| `GET /me/gacha` | `gacha_ticket_grants` `characters` `point_transactions` | 입장할 때 티켓 지급 |
| `POST /me/gacha/pulls` | 위와 같음, `gacha_pulls` `gacha_draws`, 펫이 나오면 `pets` | 입력 |
| `GET /auth/csrf-token` | 없음 | |
| `GET /health` | DB 연결 | |
| `PUT /internal/v1/positions` | `character_positions` `users` | Colyseus |
| `GET /internal/v1/characters/{user_id}` | `characters` `users` `drink_orders` `pets` | 캐릭터 저장, 닉네임 변경, 음료 주문, 펫 데리고 나가기, 펫 이름 짓기 |
| `POST /internal/v1/chat-messages` | `chat_messages` `users` | Colyseus |
| `POST /internal/v1/popularity-votes` | `popularity_votes` `users` | Colyseus |
| `POST /internal/v1/study-sessions`<br>`PATCH /internal/v1/study-sessions/{session_id}` | `study_sessions` `point_transactions` `drink_orders` `users` `profiles` | Colyseus |
| 로그인, 교육생·모집글·공모전 검색과 상세 | 활동 로그 파일 → `activity_events` | `activity_log_load` (30분) |

## 응답 객체

| 객체 | 필드 |
|---|---|
| **Code** | `verification_token` `code` `command` `expires_in:int` `resend_after:int` |
| **UserSummary** | `user_id` `login_id` `nickname` (아직 정하지 않았으면 null. 다른 사람에게는 `이름 없음`으로 준다) |
| **Me** | **UserSummary** + `nickname_changes_left:int` `nickname_change_limit:int` `mattermost_username` `is_staff:bool` `has_profile:bool` `needs_onboarding:bool` `has_character:bool` |
| **Technology** | `id` `name` `aliases:[]` |
| **Project** | `id` `title` `description` `role` `url` `started_on` `ended_on` |
| **Profile** | `user_id` `photo_url` `introduction` `participation_status` `campus` `cohort:int` `class_no:int` `desired_roles:[]` `interest_domains:[]` `technologies:Technology[]` `projects:Project[]` `study_minutes:int` `popularity:int` `updated_at` |
| **StudentSummary** | `user_id` `nickname` `photo_url` `participation_status` `campus` `cohort:int` `class_no:int` `desired_roles:[]` `interest_domains:[]` `technologies:Technology[]` |
| **Student** | **StudentSummary** + `mattermost_username` `introduction` `projects:Project[]` `popularity:int` `github:Github` |
| **Github** | `login` `last_synced_at` `total_contributions:int` `contributions:[]` (`date` `count:int`) `repositories:[]` (`name` `description` `primary_language` `topics:[]` `html_url` `pushed_at`) |
| **GithubLink** | `login` `consented_at` `sync_status` `last_synced_at` `repository_count:int` `total_contributions:int` `error_message` |
| **PostSummary** | `id` `kind` `title` `status` `roles:[]` `technologies:Technology[]` `author` (`user_id` `nickname`) `contest_id` `contest_title` `contest_url` `external_url` `created_at` |
| **Post** | `id` `kind` `title` `description` `status` `roles:[]` `technologies:Technology[]` `author` (`user_id` `nickname` `mattermost_username`) `contest` (`id` `source_title` `source_url` `apply_ends_on`) `external_url` `closed_at` `created_at` `updated_at` |
| **ContestSummary** | `id` `source_title` `kind` `summary` `organizer` `apply_starts_on` `apply_ends_on` `technologies:Technology[]` `eligibility:[]` `field:[]` `region` `source_published_at` |
| **Contest** | **ContestSummary** + `source_url` `source_category` `source_description` `is_dev_related:bool` `field_raw` `region_raw` `activity_period` `prize` |
| **Recommendation** | `id` `kind` `items:[]` (`rank:int` `match_type` `score:float` `reason` `evidence:[]` `student`·`post`·`contest` 중 하나) `created_at` |
| **Conversation** | `id` `title` `updated_at` |
| **Message** | `id` `role` `content` `tool_name` `tool_payload` `created_at` |
| **ChatMessage** | `id` `sender` (`user_id` `nickname`) `channel_no:int` `content` `sent_at` |
| **Character** | `avatar_key` `skin_color` `outfit:Outfit` `pending_guides:[]` `updated_at` |
| **Outfit** | `hair` `hair_color` `hat` `glasses` `top` `bottom` `shoes` `laptop` `vehicle` `vehicle_color` `riding:bool` |
| **Pet** | `pet_key` `nickname` (이름이 없으면 null) |
| **MyPets** | `items:Pet[]` `active_pet_key` (데리고 있는 펫이 없으면 null). `config/items.json`에 없는 펫은 뺀다 |

## 정해진 값

| 필드 | 값 |
|---|---|
| `participation_status` | `SEEKING` 팀 구하는 중, `IN_TEAM` 팀 있음, `NOT_SEEKING` 구하지 않음 |
| 인증 `status` | `PENDING` 대기, `VERIFIED` 완료, `EXPIRED` 만료, `CONSUMED` 사용함 |
| 모집글 `status` | `OPEN` 모집 중, `CLOSED` 마감 |
| 모집글 `kind` | `CONTEST` 공모전, `HACKATHON` 해커톤, `PROJECT` 프로젝트, `OTHER` 기타 |
| 공모전 `kind` | `CONTEST` 공모전, `HACKATHON` 해커톤, `EVENT` 행사, `OTHER` 기타 |
| `eligibility` | `누구나` `일반인` `대학생` `대학원생` `고등학생` `중학생` `청소년` `기타` |
| `field` | `웹` `모바일` `AI/데이터` `게임` `기타` |
| `region` | `전국`, 시·도 짧은 이름(`서울` `경기` …) |
| `sort` | 교육생 `latest`, 모집글 `latest` `oldest`, 공모전 `latest` `deadline` |
| `notification_status`, `receipt_status` | `SENT` 보냄, `FAILED` 실패 |
| `github` | `connect` 연동, `disconnect` 해제(프로필 저장만) |
| `sync_status` | `PENDING` 수집 전, `COLLECTING` 수집 중, `SUCCEEDED` 성공, `FAILED` 실패 |
| 추천 `kind` | `TEAMMATE` 팀원, `TEAM` 팀, `CONTEST` 공모전 |
| `match_type` | `EXACT` 조건 일치, `SIMILAR` 유사 (`TEAMMATE`만) |
| `role` (메시지) | `USER` 사용자, `ASSISTANT` 안내원, `TOOL` 도구 |
| `guide_key` | `MOVE` 이동, `BOARD` 게시판, `STUDY` 공부 모드 |
| `draw_count` | `1` `10` |
| `paid_with` | `TICKET` 티켓, `POINT` 포인트 |
| `grade` | `COMMON` 일반, `RARE` 희귀, `EPIC` 영웅, `LEGENDARY` 전설 |
| `direction` | `N` `NE` `E` `SE` `S` `SW` `W` `NW` |
| 공부 `status` | `ENDED` 종료 |

## 응답 예시

명세의 예시이며 실제 응답은 아니다.

<details>
<summary>교육생 탐색 <code>GET /api/v1/students</code></summary>

```json
{"data": {"items": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "photo_url": null, "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

</details>

<details>
<summary>팀원 추천 <code>POST /api/v1/recommendations</code></summary>

```json
{"kind": "TEAMMATE", "conditions": {"roles": ["백엔드"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}, "include_similar": false, "size": 5}
```

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [{"rank": 1, "match_type": "EXACT", "score": 0.87, "reason": "Django 저장소를 최근까지 운영했고 팀을 구하는 중입니다.", "evidence": [{"source_type": "GITHUB_REPOSITORY", "source_id": "f0e1d2c3-b4a5-4968-8776-655443322110", "excerpt": "books: 도서 추천"}], "student": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}]}}], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
```

</details>

<details>
<summary>연락 <code>POST /api/v1/recruitment-posts/{post_id}/contacts</code></summary>

```json
{"data": {"notification_status": "SENT", "receipt_status": "SENT"}, "error": null, "meta": {}}
```

</details>

<details>
<summary>오류</summary>

```json
{"data": null, "error": {"code": "AI_UNAVAILABLE", "message": "추천을 잠시 사용할 수 없습니다."}, "meta": {}}
```

</details>
