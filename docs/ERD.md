# ERD

PostgreSQL 스키마의 설계 문서다. 결정 이유는 [DECISIONS.md](DECISIONS.md)에 있다.

## 공통 규칙

- 모든 테이블의 PK는 `id uuid`이고 DB 기본값 `gen_random_uuid()`(UUIDv4)로 만든다. 데이터를 넣는 쪽은 `id`를 보내지 않는다. 아래 컬럼 표에서는 `id`를 생략한다.
- 시각은 모두 `timestamptz`다.
- 상태값은 `varchar`에 저장한다. 허용 값 검증은 애플리케이션이 하고 DB `CHECK`는 두지 않는다.
- 삭제는 soft delete다. `deleted_at`이 있는 테이블은 행을 지우지 않는다. 조회할 때 `deleted_at IS NULL` 조건을 붙인다.
- 검색 색인 배치는 `updated_at`으로 바뀐 행을 찾는다. 연결 행, 하위 항목, 팀원 수가 바뀌면 부모 행의 `updated_at`을 갱신한다.
- 팀 테이블은 없다. 모집글이 곧 팀이다. 팀원은 모집글 작성자, 수락된 참여 요청의 신청자, 수락된 참여 제안의 대상자다.
- 임베딩 벡터는 Elasticsearch에만 둔다.
- 스키마는 Django Migration으로만 바꾼다. Django 내장 테이블은 이 문서에서 뺀다.
- NULL 열의 `O`는 NULL 허용, 빈칸은 NOT NULL이다.

## 데이터 구분

| 구분 | 뜻 | 테이블 |
|---|---|---|
| 서비스 원본 | 사용자가 입력했거나 서비스에서 발생한 데이터 | A 절 |
| 외부 원천(raw) | 외부에서 받은 응답을 그대로 담은 데이터 | B 절 |
| 가공 | 원천이나 서비스 원본에서 만들어 낸 데이터 | C 절 |

## A. 서비스 원본

### A-1. 계정·프로필·기술

```mermaid
erDiagram
    users ||--o| profiles : "프로필"
    users ||--o{ refresh_tokens : "재발급 토큰"
    profiles ||--o{ profile_projects : "프로젝트 경험"
    profiles ||--o{ profile_technologies : "보유 기술"
    technologies ||--o{ profile_technologies : ""
    technologies ||--o{ technology_aliases : "별칭"
    users {
        uuid id PK
        varchar login_id UK
        varchar nickname UK
        varchar mattermost_username UK
    }
    refresh_tokens {
        uuid id PK
        uuid user_id FK
        varchar token_hash UK
    }
    mattermost_verifications {
        uuid id PK
        varchar mattermost_user_id
    }
    profiles {
        uuid id PK
        uuid user_id FK, UK
    }
    profile_projects {
        uuid id PK
        uuid profile_id FK
    }
    technologies {
        uuid id PK
        varchar name UK
    }
    technology_aliases {
        uuid id PK
        uuid technology_id FK
        varchar alias UK
    }
    profile_technologies {
        uuid id PK
        uuid profile_id FK, UK
        uuid technology_id FK, UK
    }
```

#### users

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| login_id | varchar(50) | UK | | 로그인 아이디 |
| password | varchar(128) | | | Django 비밀번호 해시 |
| nickname | varchar(30) | UK | | 화면 표시 이름 |
| mattermost_user_id | varchar(26) | UK | O | 웹훅만 쓰는 동안은 비운다 |
| mattermost_username | varchar(64) | UK | | DM 대상이자 교육생 식별 |
| mattermost_verified_at | timestamptz | | | 인증 시각 |
| privacy_consented_at | timestamptz | | | 개인정보 수집에 동의한 시각 |
| is_staff | boolean | | | 관리자 여부 |
| last_login | timestamptz | | O | |
| failed_login_count | smallint | | | 연속으로 틀린 횟수. 기본값 0 |
| locked_until | timestamptz | | O | 이 시각까지 로그인을 막는다 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 탈퇴 시각. 재가입하면 비우고 같은 행을 다시 쓴다 |

#### refresh_tokens

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| token_hash | varchar(128) | UK | | 재발급 토큰의 해시 |
| expires_at | timestamptz | | | |
| revoked_at | timestamptz | | O | 교체, 로그아웃, 탈퇴, 비밀번호 재설정 때 채운다 |
| created_at | timestamptz | | | |

#### mattermost_verifications

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| mattermost_user_id | varchar(26) | | O | 가입 전이라 FK가 없다. 웹훅만 쓰는 동안은 비운다 |
| mattermost_username | varchar(64) | | | |
| code_hash | varchar(128) | | | DM으로 보낸 코드의 해시 |
| purpose | varchar(20) | | | `SIGNUP`, `PASSWORD_RESET` |
| expires_at | timestamptz | | | |
| consumed_at | timestamptz | | O | 사용한 시각 |
| attempt_count | smallint | | | 틀린 횟수. 기본값 0 |
| created_at | timestamptz | | | |

#### profiles

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| introduction | text | | O | 소개 |
| participation_status | varchar(20) | | | `SEEKING`, `IN_TEAM`, `NOT_SEEKING`. 본인이 입력 |
| campus | varchar(20) | | O | 캠퍼스 코드. 지금은 `DAEJEON`만. 본인이 입력 |
| cohort | smallint | | O | 기수. `16`, `17`. 본인이 입력 |
| class_no | smallint | | O | 반. 1~6. 본인이 입력 |
| onboarded_at | timestamptz | | O | 가입 직후 질문을 끝내거나 건너뛴 시각. 비면 아직 |
| desired_roles | text[] | | | 희망 직무. 자유 입력 |
| interest_domains | text[] | | | 관심 분야. 자유 입력 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

#### profile_projects

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| profile_id | uuid | FK | | profiles |
| title | varchar(100) | | | |
| description | text | | | |
| role | varchar(50) | | O | 맡은 역할 |
| url | text | | O | |
| started_on | date | | O | |
| ended_on | date | | O | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

#### technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| name | varchar(50) | UK | | 대표 표기 |
| created_at | timestamptz | | | |

#### technology_aliases

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| technology_id | uuid | FK | | technologies |
| alias | varchar(50) | UK | | 소문자로 저장한 다른 표기 |

#### profile_technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| profile_id | uuid | FK, UK | | (profile_id, technology_id) 유일 |
| technology_id | uuid | FK, UK | | technologies |

### A-2. 모집·매칭·알림

```mermaid
erDiagram
    users ||--o{ recruitment_posts : "작성"
    contests |o--o{ recruitment_posts : "기반 활동"
    recruitment_posts ||--o{ recruitment_post_technologies : "필요 기술"
    technologies ||--o{ recruitment_post_technologies : ""
    recruitment_posts ||--o{ join_requests : "받은 요청"
    users ||--o{ join_requests : "신청"
    recruitment_posts ||--o{ join_proposals : "보낸 제안"
    users ||--o{ join_proposals : "받음"
    users ||--o{ notification_logs : "수신"
    users |o--o{ notification_logs : "발신"
    recruitment_posts |o--o{ notification_logs : ""
    join_requests |o--o{ notification_logs : ""
    join_proposals |o--o{ notification_logs : ""
    recruitment_posts {
        uuid id PK
        uuid author_id FK
        uuid contest_id FK
    }
    recruitment_post_technologies {
        uuid id PK
        uuid post_id FK, UK
        uuid technology_id FK, UK
    }
    join_requests {
        uuid id PK
        uuid post_id FK
        uuid applicant_id FK
    }
    join_proposals {
        uuid id PK
        uuid post_id FK
        uuid invitee_id FK
    }
    notification_logs {
        uuid id PK
        uuid recipient_id FK
        uuid sender_id FK
        uuid recruitment_post_id FK
        uuid join_request_id FK
        uuid join_proposal_id FK
    }
```

#### recruitment_posts

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| author_id | uuid | FK | | users |
| contest_id | uuid | FK | O | 공모전 기반 모집글 |
| title | varchar(100) | | | |
| description | text | | | 프로젝트 내용 |
| headcount | smallint | | | 모집 인원(작성자 제외) |
| roles | text[] | | | 필요한 직무. 자유 입력 |
| status | varchar(20) | | | `OPEN`, `CLOSED` |
| closed_at | timestamptz | | O | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

#### recruitment_post_technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| post_id | uuid | FK, UK | | (post_id, technology_id) 유일 |
| technology_id | uuid | FK, UK | | technologies |

#### join_requests (학생 → 모집글)

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| post_id | uuid | FK | | recruitment_posts |
| applicant_id | uuid | FK | | users |
| message | text | | O | |
| status | varchar(20) | | | `PENDING`, `ACCEPTED`, `REJECTED`, `CANCELED` |
| responded_at | timestamptz | | O | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

부분 유니크: (post_id, applicant_id), `status = 'PENDING'`인 행만.

#### join_proposals (모집글 → 학생)

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| post_id | uuid | FK | | recruitment_posts. 제안자는 작성자다 |
| invitee_id | uuid | FK | | users |
| message | text | | O | |
| status | varchar(20) | | | `PENDING`, `ACCEPTED`, `REJECTED`, `CANCELED` |
| responded_at | timestamptz | | O | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

부분 유니크: (post_id, invitee_id), `status = 'PENDING'`인 행만.

#### notification_logs

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| recipient_id | uuid | FK | | users |
| kind | varchar(30) | | | `JOIN_REQUEST`, `JOIN_PROPOSAL`, `REQUEST_RESPONSE`, `PROPOSAL_RESPONSE`, `CONTACT` |
| sender_id | uuid | FK | O | users. `CONTACT`일 때 보낸 사람 |
| recruitment_post_id | uuid | FK | O | 모집글을 보고 연락했을 때 |
| join_request_id | uuid | FK | O | 요청 알림일 때 |
| join_proposal_id | uuid | FK | O | 제안 알림일 때 |
| status | varchar(20) | | | `PENDING`, `SENT`, `FAILED` |
| attempt_count | smallint | | | |
| error_message | text | | O | |
| sent_at | timestamptz | | O | |
| created_at | timestamptz | | | |

부분 유니크: `kind = 'CONTACT'`이고 `status`가 `FAILED`가 아닌 행만.

- (sender_id, recruitment_post_id)
- (sender_id, recipient_id), `recruitment_post_id`가 `NULL`인 행만

### A-3. 메타버스

```mermaid
erDiagram
    users ||--o| characters : "외형"
    users ||--o| character_positions : "마지막 위치"
    users ||--o{ chat_messages : "작성"
    users ||--o{ study_sessions : "공부"
    users ||--o{ point_transactions : "포인트"
    study_sessions ||--o| point_transactions : "적립"
    characters {
        uuid id PK
        uuid user_id FK, UK
    }
    character_positions {
        uuid id PK
        uuid user_id FK, UK
    }
    chat_messages {
        uuid id PK
        uuid sender_id FK
    }
    study_sessions {
        uuid id PK
        uuid user_id FK
    }
    point_transactions {
        uuid id PK
        uuid user_id FK
        uuid study_session_id FK, UK
    }
```

#### characters

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| avatar_key | varchar(50) | | | 캐릭터 리소스 이름 |
| outfit | jsonb | | | 부위별 옷 이름과 머리색. 기본값 `{}` |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

#### character_positions

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | 사용자당 한 행 |
| map_key | varchar(50) | | | 접속한 맵 |
| x | double precision | | | |
| y | double precision | | | |
| direction | varchar(10) | | | `UP`, `DOWN`, `LEFT`, `RIGHT` |
| updated_at | timestamptz | | | |

#### chat_messages

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| sender_id | uuid | FK | | users |
| map_key | varchar(50) | | | 대화한 맵 |
| channel_no | smallint | | | 대화한 채널 번호 |
| content | varchar(500) | | | |
| sent_at | timestamptz | | | 실시간 서버가 받은 시각 |
| created_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

#### study_sessions

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| started_at | timestamptz | | | |
| ended_at | timestamptz | | O | 정상으로 끝난 시각 |
| discarded_at | timestamptz | | O | 끝 신호 없이 새로 시작해서 버린 시각 |

`ended_at`과 `discarded_at`이 둘 다 NULL인 행은 사용자당 1건이다(부분 UNIQUE).

#### point_transactions

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| kind | varchar(20) | | | `STUDY`, `PURCHASE` |
| amount | integer | | | 적립은 양수, 구매는 음수 |
| study_session_id | uuid | FK, UK | O | 적립의 근거 |
| item_key | varchar(80) | | O | 산 상품. `config/items.json`의 키 |
| created_at | timestamptz | | | |

- 잔액 컬럼은 없다. 잔액은 `amount`의 합이다.
- `item_key`가 있는 행은 사용자와 상품마다 1건이다(부분 UNIQUE). 이 행이 곧 소유 기록이다.

### A-4. AI 추천·Agent

```mermaid
erDiagram
    users ||--o{ recommendation_requests : "요청"
    recruitment_posts |o--o{ recommendation_requests : "기준 모집글"
    agent_messages |o--o{ recommendation_requests : "대화에서 요청"
    recommendation_requests ||--o{ recommendation_items : "결과"
    users |o--o{ recommendation_items : "추천 교육생"
    recruitment_posts |o--o{ recommendation_items : "추천 팀"
    contests |o--o{ recommendation_items : "추천 공모전"
    users ||--o{ agent_conversations : "대화"
    agent_conversations ||--o{ agent_messages : "메시지"
    recommendation_requests {
        uuid id PK
        uuid requester_id FK
        uuid post_id FK
        uuid agent_message_id FK
    }
    recommendation_items {
        uuid id PK
        uuid request_id FK, UK
        smallint rank UK
        uuid target_user_id FK
        uuid target_post_id FK
        uuid target_contest_id FK
    }
    agent_conversations {
        uuid id PK
        uuid user_id FK
    }
    agent_messages {
        uuid id PK
        uuid conversation_id FK
    }
```

#### recommendation_requests

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| requester_id | uuid | FK | | users |
| kind | varchar(20) | | | `TEAMMATE`(M16), `TEAM`(S09), `CONTEST`(S10) |
| post_id | uuid | FK | O | 팀원 추천의 기준 모집글 |
| agent_message_id | uuid | FK | O | Agent가 호출한 경우 |
| conditions | jsonb | | | 입력 조건(직무, 기술 등) |
| model_name | varchar(100) | | | 사용한 모델 |
| status | varchar(20) | | | `SUCCEEDED`, `FAILED` |
| created_at | timestamptz | | | |

#### recommendation_items

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| request_id | uuid | FK, UK | | (request_id, rank) 유일 |
| rank | smallint | UK | | |
| score | double precision | | | |
| reason | text | | | 추천 이유 |
| evidence | jsonb | | | 근거(출처 종류, 출처 ID, 발췌) |
| target_user_id | uuid | FK | O | 셋 중 하나만 채운다. 앱이 검사한다 |
| target_post_id | uuid | FK | O | |
| target_contest_id | uuid | FK | O | |
| created_at | timestamptz | | | |

#### agent_conversations

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| title | varchar(100) | | | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

#### agent_messages

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| conversation_id | uuid | FK | | agent_conversations |
| role | varchar(20) | | | `USER`, `ASSISTANT`, `TOOL` |
| content | text | | | |
| tool_name | varchar(50) | | O | |
| tool_payload | jsonb | | O | 호출 인자와 결과 |
| created_at | timestamptz | | | |

### A-5. 활동 로그

이벤트 종류마다 테이블을 둔다. 매칭 이벤트(요청, 제안, 응답)는 A-2의 시각 컬럼을 그대로 쓰고 따로 쌓지 않는다.

```mermaid
erDiagram
    users ||--o{ search_events : ""
    users ||--o{ profile_view_events : ""
    users ||--o{ post_view_events : ""
    users ||--o{ contest_view_events : ""
    users ||--o{ mode_switch_events : ""
    users ||--o{ facility_interaction_events : ""
    users ||--o{ profile_view_events : "조회 대상"
    recruitment_posts ||--o{ post_view_events : ""
    contests ||--o{ contest_view_events : ""
    search_events {
        uuid id PK
        uuid user_id FK
    }
    profile_view_events {
        uuid id PK
        uuid user_id FK
        uuid target_user_id FK
    }
    post_view_events {
        uuid id PK
        uuid user_id FK
        uuid post_id FK
    }
    contest_view_events {
        uuid id PK
        uuid user_id FK
        uuid contest_id FK
    }
    mode_switch_events {
        uuid id PK
        uuid user_id FK
    }
    facility_interaction_events {
        uuid id PK
        uuid user_id FK
    }
```

모든 이벤트 테이블의 공통 컬럼. `id`가 이벤트 ID다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| occurred_at | timestamptz | | | 발생 시각 |

테이블별 추가 컬럼.

| 테이블 | 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|---|
| search_events | mode | varchar(20) | | | `WEB`, `METAVERSE` |
| search_events | target_kind | varchar(20) | | | `STUDENT`, `POST`, `CONTEST` |
| search_events | keyword | text | | O | 검색어 |
| search_events | filters | jsonb | | | 적용한 필터 |
| search_events | result_count | integer | | | |
| profile_view_events | mode | varchar(20) | | | |
| profile_view_events | target_user_id | uuid | FK | | users |
| post_view_events | mode | varchar(20) | | | |
| post_view_events | post_id | uuid | FK | | recruitment_posts |
| contest_view_events | mode | varchar(20) | | | |
| contest_view_events | contest_id | uuid | FK | | contests |
| mode_switch_events | from_mode | varchar(20) | | | |
| mode_switch_events | to_mode | varchar(20) | | | |
| facility_interaction_events | facility_key | varchar(50) | | | 시설 이름 |

## B. 외부 원천(raw)

원본 응답을 JSONB에 통째로 담는다. 같은 항목을 다시 받으면 같은 행을 덮어쓴다(upsert). 예전 내용은 남지 않는다.

```mermaid
erDiagram
    users ||--o| github_accounts : "연동"
    github_accounts ||--o{ github_raw_items : "응답"
    collection_runs ||--o{ github_raw_items : ""
    collection_runs ||--o{ contest_raw_items : ""
    github_accounts |o--o{ collection_runs : "수집 대상"
    github_accounts {
        uuid id PK
        uuid user_id FK, UK
        bigint github_user_id UK
    }
    collection_runs {
        uuid id PK
        uuid github_account_id FK
    }
    github_raw_items {
        uuid id PK
        uuid github_account_id FK, UK
        varchar resource UK
        text external_key UK
        uuid collection_run_id FK
    }
    contest_raw_items {
        uuid id PK
        varchar provider UK
        text external_key UK
        uuid collection_run_id FK
    }
```

#### github_accounts

사용자가 직접 등록하는 값이라 원천은 아니지만, 수집의 기준이라 여기에 둔다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| login | varchar(39) | | | 등록한 GitHub 아이디 |
| github_user_id | bigint | UK | O | 온보딩이나 첫 수집 때 채운다. 연동을 해제하거나 다른 아이디로 바꾸면 비운다 |
| consented_at | timestamptz | | | 수집 동의 시각 |
| last_synced_at | timestamptz | | O | 마지막 수집 성공 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 연동 해제 |

#### collection_runs

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| source | varchar(20) | | | `CONTEST_RSS`, `GITHUB` |
| github_account_id | uuid | FK | O | 계정 단위 수집일 때 |
| status | varchar(20) | | | `RUNNING`, `SUCCEEDED`, `FAILED` |
| started_at | timestamptz | | | |
| finished_at | timestamptz | | O | |
| fetched_count | integer | | | 받은 수 |
| saved_count | integer | | | 저장한 수 |
| failed_count | integer | | | 실패한 수 |
| error_message | text | | O | |

#### github_raw_items

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| github_account_id | uuid | FK, UK | | (github_account_id, resource, external_key) 유일 |
| resource | varchar(30) | UK | | `USER`, `REPOSITORY`, `CONTRIBUTION_CALENDAR` |
| external_key | text | UK | | GitHub ID. 달력은 `calendar` 고정 |
| payload | jsonb | | | 원본 응답 |
| collected_at | timestamptz | | | |
| collection_run_id | uuid | FK | O | |

#### contest_raw_items

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| provider | varchar(30) | UK | | 공급자 ID. (provider, external_key) 유일 |
| external_key | text | UK | | RSS `guid` |
| payload | jsonb | | | 원본 항목 |
| collected_at | timestamptz | | | |
| collection_run_id | uuid | FK | O | |

## C. 가공

### C-1. GitHub·공모전

```mermaid
erDiagram
    github_accounts ||--o{ github_repositories : "저장소"
    github_accounts ||--o{ github_daily_contributions : "일별 기여"
    github_repositories ||--o{ github_repository_technologies : "추출 기술"
    technologies ||--o{ github_repository_technologies : ""
    contest_raw_items ||--o| contests : "가공"
    contests ||--o{ contest_technologies : "추출 기술"
    technologies ||--o{ contest_technologies : ""
    github_repositories {
        uuid id PK
        uuid github_account_id FK, UK
        bigint github_repo_id UK
    }
    github_daily_contributions {
        uuid id PK
        uuid github_account_id FK, UK
        date contributed_on UK
    }
    github_repository_technologies {
        uuid id PK
        uuid repository_id FK, UK
        uuid technology_id FK, UK
    }
    contests {
        uuid id PK
        uuid raw_item_id FK, UK
    }
    contest_technologies {
        uuid id PK
        uuid contest_id FK, UK
        uuid technology_id FK, UK
    }
```

#### github_repositories

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| github_account_id | uuid | FK, UK | | (github_account_id, github_repo_id) 유일 |
| github_repo_id | bigint | UK | | GitHub 저장소 ID |
| name | varchar(100) | | | |
| description | text | | O | |
| primary_language | varchar(50) | | O | |
| topics | text[] | | | |
| html_url | text | | | |
| pushed_at | timestamptz | | O | |
| is_fork | boolean | | | |
| is_archived | boolean | | | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 원본이 사라진 저장소 |

#### github_daily_contributions

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| github_account_id | uuid | FK, UK | | (github_account_id, contributed_on) 유일 |
| contributed_on | date | UK | | GitHub 달력의 날짜 |
| contribution_count | integer | | | |
| collected_at | timestamptz | | | |

#### github_repository_technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| repository_id | uuid | FK, UK | | (repository_id, technology_id) 유일 |
| technology_id | uuid | FK, UK | | 언어·토픽을 별칭으로 맞춘 결과 |

#### contests

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| raw_item_id | uuid | FK, UK | | contest_raw_items |
| source_title | text | | | RSS `title` |
| source_url | text | | | RSS `link`. 주최기관 공고 URL과 다르다 |
| source_category | varchar(100) | | O | RSS `category` |
| source_description | text | | O | RSS `description`. 발췌문일 수 있다 |
| source_published_at | timestamptz | | O | RSS `pubDate` |
| kind | varchar(20) | | O | 분류 결과. `CONTEST`, `HACKATHON`, `EVENT`, `OTHER` |
| is_dev_related | boolean | | O | 개발 관련 여부 |
| summary | text | | O | 요약 |
| organizer | text | | O | 주최. RSS에 없어 추출한다 |
| apply_starts_on | date | | O | 접수 시작일 |
| apply_ends_on | date | | O | 접수 마감일 |
| eligibility | text | | O | 참가 조건 |
| processed_at | timestamptz | | O | 가공 전이면 NULL |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

#### contest_technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| contest_id | uuid | FK, UK | | (contest_id, technology_id) 유일 |
| technology_id | uuid | FK, UK | | technologies |

### C-2. 일별 집계

지표마다 테이블을 둔다. 같은 날짜를 다시 집계하면 같은 행을 덮어쓴다.

```mermaid
erDiagram
    technologies ||--o{ daily_technology_stats : ""
    daily_technology_stats {
        uuid id PK
        date stat_date UK
        uuid technology_id FK, UK
    }
    daily_recruitment_stats {
        uuid id PK
        date stat_date UK
    }
    daily_matching_stats {
        uuid id PK
        date stat_date UK
    }
```

#### daily_technology_stats

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| stat_date | date | UK | | (stat_date, technology_id) 유일. 한국 시간 기준 |
| technology_id | uuid | FK, UK | | |
| demand_post_count | integer | | | 이 기술을 요구하는 모집 중 글 수 |
| supply_user_count | integer | | | 이 기술을 보유한 교육생 수 |
| aggregated_at | timestamptz | | | |

#### daily_recruitment_stats

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| stat_date | date | UK | | |
| open_post_count | integer | | | 모집 중 |
| created_post_count | integer | | | 그날 생성 |
| closed_post_count | integer | | | 그날 마감 |
| seeking_user_count | integer | | | 팀 구하는 교육생 |
| aggregated_at | timestamptz | | | |

#### daily_matching_stats

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| stat_date | date | UK | | |
| request_count | integer | | | 그날 참여 요청 |
| accepted_request_count | integer | | | 그날 수락된 요청 |
| proposal_count | integer | | | 그날 참여 제안 |
| accepted_proposal_count | integer | | | 그날 수락된 제안 |
| aggregated_at | timestamptz | | | |

## 기능별 사용 테이블

| 기능 | 테이블 |
|---|---|
| M01 회원가입·로그인 | users, mattermost_verifications, refresh_tokens |
| M02 프로필 | profiles, profile_projects, profile_technologies, technologies, technology_aliases |
| M03 참여 상태 | profiles |
| M04 모집글 | recruitment_posts, recruitment_post_technologies |
| M05 팀 탐색 | recruitment_posts, recruitment_post_technologies, search_events |
| M06 교육생 탐색 | users, profiles, profile_technologies, search_events |
| M07 참여 요청 | join_requests |
| M08 합류 제안 | join_proposals |
| M09 요청·응답 관리 | join_requests, join_proposals |
| M10 Mattermost 연동 | users, notification_logs |
| M11 공모전 수집 | contest_raw_items, collection_runs |
| M12 데이터 가공 | contests, contest_technologies |
| M13 GitHub 연동 | github_accounts, github_raw_items, github_repositories, github_repository_technologies, github_daily_contributions, collection_runs |
| M14 공모전 탐색 | contests, contest_technologies, contest_view_events, search_events |
| M15 공모전 기반 모집 | recruitment_posts(contest_id), contests |
| M16 팀원 추천 | recommendation_requests, recommendation_items, profiles, github_repositories |
| M17 탐색 Agent | agent_conversations, agent_messages, recommendation_requests |
| M18 실시간 처리 | 활동 로그 테이블, 원천 테이블 |
| M19 정기 집계 | daily_technology_stats, daily_recruitment_stats, daily_matching_stats |
| M20 저장·검색 | 원천·가공 테이블. 색인과 장기 보관은 별도 문서 |
| M21 일반 웹 | 전용 테이블 없음 |
| S01 메타버스 | characters, character_positions |
| S02 모드 전환 | mode_switch_events |
| S03 캐릭터 | characters, character_positions |
| 상점 | point_transactions, characters. 상품 목록과 가격은 정적 설정 |
| 공부 모드 | study_sessions, point_transactions |
| S04 실시간 동기화 | character_positions. 접속 상태는 실시간 서버 메모리 |
| S05 시설 상호작용 | facility_interaction_events. 시설 목록은 정적 설정 |
| S06 사용자 상호작용 | profile_view_events, join_proposals |
| S07 실시간 채팅 | chat_messages |
| S09 팀 추천 | recommendation_requests, recommendation_items |
| S10 공모전 추천 | recommendation_requests, recommendation_items |
| S11 Mattermost 알림 | notification_logs |
| S12 통계 시각화 | daily_technology_stats, daily_recruitment_stats, daily_matching_stats |

## 가정

결정 질문 없이 채운 항목이다. 틀리면 고친다.

1. 같은 모집글에 대기 중인 요청(또는 제안)은 사용자당 1건이다. 거절된 뒤에는 다시 보낼 수 있다.
2. `headcount`는 작성자를 뺀 모집 인원이다.
3. 희망 직무, 관심 분야, 모집 직무는 자유 입력 문자열을 여러 개 담는 `text[]`다.
4. 연결 테이블(`*_technologies`, `technology_aliases`)은 soft delete 대상이 아니다. 목록을 고치면 행을 지우고 다시 넣는다.
5. 사용자당 GitHub 계정은 1개다. 아이디를 등록받고 공개 정보만 수집한다. GitHub 토큰은 저장하지 않는다.
6. RSS 최신 목록에서 빠진 공모전은 지우지 않는다.
7. 채팅은 같은 맵의 같은 채널에만 보인다. 1:1 대화는 없다.
8. 활동 로그 종류는 검색, 프로필 조회, 모집글 조회, 공모전 조회, 모드 전환, 시설 상호작용이다.
9. 일별 집계의 날짜는 한국 시간 기준이다.
10. 팀에서 나가는 기능은 범위에 없다.
