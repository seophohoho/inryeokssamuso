# ERD

PostgreSQL 스키마의 설계 문서다. 결정 이유는 [DECISIONS.md](DECISIONS.md)에 있다.

## 공통 규칙

- 모든 테이블의 PK는 `id uuid`이고 DB 기본값 `gen_random_uuid()`(UUIDv4)로 만든다. 데이터를 넣는 쪽은 `id`를 보내지 않는다. 아래 컬럼 표에서는 `id`를 생략한다.
- 시각은 모두 `timestamptz`다.
- 상태값은 `varchar`에 저장한다. 허용 값 검증은 애플리케이션이 하고 DB `CHECK`는 두지 않는다.
- 삭제는 soft delete다. `deleted_at`이 있는 테이블은 행을 지우지 않는다. 조회할 때 `deleted_at IS NULL` 조건을 붙인다.
- 검색 색인 배치는 `updated_at`으로 바뀐 행을 찾는다. 연결 행이나 하위 항목이 바뀌면 부모 행의 `updated_at`을 갱신한다.
- 팀 테이블은 없다. 누가 팀원이 되었는지는 저장하지 않는다. 작성자와 교육생이 Mattermost로 직접 정한다(D196).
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
| mattermost_user_id | varchar(26) | UK | O | 슬래시 커맨드 인증 시 Mattermost가 넘겨준 고유 ID. 이전 가입 계정은 비어 있다가 재설정 시 채운다 |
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
| mattermost_user_id | varchar(26) | | O | 슬래시 커맨드로 인증된 Mattermost 사용자 ID |
| mattermost_username | varchar(64) | | O | 슬래시 커맨드로 인증된 Mattermost 아이디. 인증 전에는 비운다 |
| code_hash | varchar(128) | IDX | | 화면에 띄운 6자리 코드의 해시 |
| session_token_hash | varchar(128) | UK | O | 인증을 요청한 브라우저 세션 토큰의 해시 |
| purpose | varchar(20) | | | `SIGNUP`, `PASSWORD_RESET` |
| expires_at | timestamptz | | | |
| verified_at | timestamptz | | O | Mattermost 슬래시 커맨드로 인증된 시각 |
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
| photo_key | uuid | UK | O | 프로필 사진 파일 이름. 파일은 볼륨 `profile-photos`의 `<photo_key>.webp`. 비면 사진 없음 |
| desired_roles | text[] | | | 희망 직무. 온보딩은 `config/choices.json`에서 고른다. 프로필 저장 API는 문자열을 그대로 받는다 |
| interest_domains | text[] | | | 관심 분야. 온보딩은 `config/choices.json`에서 고른다. 프로필 저장 API는 문자열을 그대로 받는다 |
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

사용자가 고른 기술과 GitHub 수집이 더한 기술이 함께 들어간다. 출처는 구별하지 않는다(D403).

### A-2. 모집·알림

```mermaid
erDiagram
    users ||--o{ recruitment_posts : "작성"
    contests |o--o{ recruitment_posts : "기반 활동"
    recruitment_posts ||--o{ recruitment_post_technologies : "필요 기술"
    technologies ||--o{ recruitment_post_technologies : ""
    users ||--o{ notification_logs : "수신"
    users |o--o{ notification_logs : "발신"
    recruitment_posts |o--o{ notification_logs : ""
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
    notification_logs {
        uuid id PK
        uuid recipient_id FK
        uuid sender_id FK
        uuid recruitment_post_id FK
    }
```

#### recruitment_posts

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| author_id | uuid | FK | | users |
| contest_id | uuid | FK | O | 공모전·해커톤 모집글이 고른 대회 |
| external_url | text | | O | 작성자가 직접 적은 대회 주소. `contest_id`와 함께 두지 않는다 |
| kind | varchar(20) | | | `CONTEST`, `HACKATHON`, `PROJECT`, `OTHER`. 앞의 둘만 `contest_id`나 `external_url` 가운데 하나가 있다 |
| title | varchar(100) | | | |
| description | text | | | 프로젝트 내용 |
| roles | text[] | | | 필요한 직무. 자유 입력 |
| status | varchar(20) | | | `OPEN`, `CLOSED` |
| closed_at | timestamptz | | O | |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

인덱스: `(created_at)`

#### recruitment_post_technologies

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| post_id | uuid | FK, UK | | (post_id, technology_id) 유일 |
| technology_id | uuid | FK, UK | | technologies |

#### notification_logs

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| recipient_id | uuid | FK | | users |
| kind | varchar(30) | | | `CONTACT` |
| sender_id | uuid | FK | O | users. 보낸 사람 |
| recruitment_post_id | uuid | FK | O | 모집글을 보고 연락했을 때 |
| status | varchar(20) | | | `PENDING`, `SENT`, `FAILED` |
| attempt_count | smallint | | | |
| error_message | text | | O | |
| sent_at | timestamptz | | O | |
| receipt_status | varchar(20) | | O | 보낸 사람에게 보낸 확인 DM의 결과. `SENT`, `FAILED`. 보내지 않았거나 결과를 적지 못했으면 비운다 |
| receipt_error_message | text | | O | 확인 DM이 실패한 이유 |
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
    study_sessions |o--o| point_transactions : "적립"
    users ||--o{ drink_orders : "음료 주문"
    drink_orders |o--o| point_transactions : "결제"
    users ||--o{ gacha_ticket_grants : "가챠 티켓"
    users ||--o{ gacha_pulls : "가챠 뽑기"
    gacha_pulls ||--|{ gacha_draws : "나온 상품"
    gacha_pulls |o--o| point_transactions : "결제"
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
        uuid drink_order_id FK, UK
        uuid gacha_pull_id FK, UK
    }
    drink_orders {
        uuid id PK
        uuid user_id FK
    }
    gacha_ticket_grants {
        uuid id PK
        uuid user_id FK
    }
    gacha_pulls {
        uuid id PK
        uuid user_id FK
    }
    gacha_draws {
        uuid id PK
        uuid pull_id FK
    }
```

#### characters

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| avatar_key | varchar(50) | | | 캐릭터 리소스 이름 |
| skin_color | varchar(7) | | | 피부색. `#rrggbb` 소문자. 몸 그림에 그려진 색은 `#dea57c` |
| outfit | jsonb | | | 부위별 옷 이름, 머리색, 노트북 이름(`laptop`), 탈것 이름(`vehicle`), 탈것 색(`vehicle_color`). 기본값 `{}`. `laptop`이 없는 옛 행은 기본 노트북으로, `vehicle`이 없는 옛 행은 타지 않은 것으로, `vehicle_color`가 없는 옛 행은 원래 색으로 읽는다 |
| pending_guides | jsonb | | | 아직 닫지 않은 튜토리얼 이름 목록. `MOVE`, `BOARD`, `STUDY`. 기본값 `[]`. 캐릭터를 처음 만들 때 셋을 모두 넣는다 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

#### character_positions

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | 사용자당 한 행 |
| map_key | varchar(50) | | | 접속한 맵 |
| x | double precision | | | |
| y | double precision | | | |
| direction | varchar(10) | | | `N`, `NE`, `E`, `SE`, `S`, `SW`, `W`, `NW` |
| updated_at | timestamptz | | | |

#### chat_messages

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| sender_id | uuid | FK | | users |
| channel_no | smallint | | | 대화한 채널 번호 |
| content | varchar(500) | | | |
| sent_at | timestamptz | | | 실시간 서버가 받은 시각 |
| created_at | timestamptz | | | |
| deleted_at | timestamptz | | O | |

인덱스: `(channel_no, sent_at)`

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
| kind | varchar(20) | | | `STUDY`, `PURCHASE`, `ORDER`, `GRANT`, `GACHA`, `PRIZE` |
| amount | integer | | | 적립은 양수, 구매와 음료 주문, 가챠(`GACHA`)는 음수. 지급(`GRANT`)은 포인트면 양수, 상품이면 0. 뽑은 상품(`PRIZE`)은 0 |
| study_session_id | uuid | FK, UK | O | 적립의 근거 |
| item_key | varchar(80) | | O | 사거나 받거나 뽑은 상품. `config/items.json`의 키 |
| drink_order_id | uuid | FK, UK | O | 음료 주문(`ORDER`)의 근거 |
| gacha_pull_id | uuid | FK, UK | O | 가챠(`GACHA`)의 근거 |
| created_at | timestamptz | | | |

- 잔액 컬럼은 없다. 잔액은 `amount`의 합이다.
- `item_key`가 있는 행은 사용자와 상품마다 1건이다(부분 UNIQUE). 이 행이 곧 소유 기록이다.

#### drink_orders

카페 음료 주문 1건이 1행이다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| drink_key | varchar(50) | | | 주문한 음료의 설정 키 |
| created_at | timestamptz | | | |

#### gacha_ticket_grants

받은 가챠 티켓 한 묶음이 1행이다. 이벤트로 200장을 받아도 1행이다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| kind | varchar(20) | | | `DAILY`(매일 주는 티켓), `EVENT`(이벤트) |
| grant_key | varchar(50) | | | `DAILY`는 받은 날(한국 시간), `EVENT`는 `config/gacha.json`의 `event_key` |
| ticket_count | smallint | | | 받은 장수 |
| remaining | smallint | | | 남은 장수. 0 이상, `ticket_count` 이하(CHECK) |
| created_at | timestamptz | | | |

- `(user_id, kind, grant_key)`는 UNIQUE다. 같은 티켓을 두 번 받지 않는다.
- 먼저 받은 묶음부터 쓴다. 기한은 없다.

#### gacha_pulls

뽑기 버튼을 누른 한 번이 1행이다. 10장 뽑기도 1행이다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| id | uuid | PK | | 화면이 만든 값이다 |
| user_id | uuid | FK | | users |
| draw_count | smallint | | | 뽑은 장수. 1 또는 10 |
| paid_with | varchar(20) | | | 낸 것. `TICKET`, `POINT` |
| created_at | timestamptz | | | |

- `POINT`면 낸 포인트가 `point_transactions`에 `GACHA` 행으로 있다. `TICKET`이면 `gacha_ticket_grants`의 `remaining`이 줄어 있다.

#### gacha_draws

나온 상품 1장이 1행이다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| pull_id | uuid | FK | | gacha_pulls |
| position | smallint | | | 뽑은 순서. 0부터 |
| grade | varchar(20) | | | 나온 등급. `COMMON`, `RARE`, `EPIC`, `LEGENDARY` |
| item_key | varchar(80) | | | 나온 상품. `config/items.json`의 키 |
| is_duplicate | boolean | | | 이미 가진 상품이라 꽝인지 |

- `(pull_id, position)`은 UNIQUE다.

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
| kind | varchar(20) | | | `TEAMMATE`(M13), `TEAM`(S07), `CONTEST`(S08) |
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
| match_type | varchar(10) | | O | 팀원 추천만 쓴다. `EXACT`(조건 일치), `SIMILAR`(유사) |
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

운영자 통계에 쓰는 행동 기록이다. 모든 행동을 테이블 하나에 담는다(D509).

```mermaid
erDiagram
    users ||--o{ activity_events : ""
    activity_events {
        uuid id PK
        uuid user_id FK
    }
```

**activity_events**

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| id | uuid | PK | | 이벤트 ID. Django가 파일에 적을 때 만든다 |
| user_id | uuid | FK | | users |
| kind | varchar(20) | | | 아래 표 |
| mode | varchar(20) | | | `WEB`, `METAVERSE` |
| occurred_at | timestamptz | | | 발생 시각 |
| target_id | uuid | | O | 조회한 대상. 가리키는 테이블이 `kind`마다 달라 FK가 없다 |
| keyword | varchar(100) | | O | 검색어 |
| result_count | integer | | O | 검색 결과 수 |

| kind | 기록하는 때 | 채우는 컬럼 |
|---|---|---|
| `LOGIN` | 아이디와 비밀번호로 로그인했을 때. 가입 직후의 자동 로그인과 토큰 재발급은 적지 않는다 | |
| `CONTEST_VIEW`, `POST_VIEW`, `STUDENT_VIEW` | 상세 조회가 성공했을 때 | target_id |
| `CONTEST_SEARCH`, `POST_SEARCH`, `STUDENT_SEARCH` | 검색어가 있는 목록 조회가 성공했을 때. 검색어 없이 조건만 고른 것은 적지 않는다 | keyword, result_count |

- 인덱스: `(kind, occurred_at)`
- 같은 사람이 같은 게시판에서 같은 검색어로 다시 찾으면, 남긴 검색부터 30초까지는 버린다(D513).
- 7일이 지난 행은 지운다(D515).
- 구매, 공부, 채팅, 연락, AI 추천, Agent 대화는 각자의 테이블이 원본이라 여기에 적지 않는다(D510).

## B. 외부 원천(raw)

원본 응답을 JSONB에 통째로 담는다. 같은 항목을 다시 받으면 같은 행을 덮어쓴다(upsert). 예전 내용은 남지 않는다.

```mermaid
erDiagram
    users ||--o| github_accounts : "연동"
    users ||--o| github_authorizations : "대기 인증"
    github_accounts ||--o{ github_raw_items : "응답"
    collection_runs |o--o{ github_raw_items : ""
    collection_runs |o--o{ contest_raw_items : ""
    github_accounts |o--o{ collection_runs : "수집 대상"
    github_accounts {
        uuid id PK
        uuid user_id FK, UK
        bigint github_user_id UK
    }
    github_authorizations {
        uuid id PK
        uuid user_id FK, UK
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

사용자가 직접 연동하는 값이라 원천은 아니지만, 수집의 기준이라 여기에 둔다.

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| login | varchar(39) | | | 인증한 GitHub 아이디 |
| github_user_id | bigint | UK | O | 연동을 확정할 때 채운다. 연동을 해제하면 비운다 |
| access_token_encrypted | text | | O | 암호화한 접근 토큰. 연동을 해제하면 비운다 |
| consented_at | timestamptz | | | 수집 동의 시각 |
| last_synced_at | timestamptz | | O | 마지막 수집 성공 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 연동 해제 |

#### github_authorizations

GitHub 인증을 마치고 저장을 기다리는 값이다(D453). 확정하거나 만료되면 행을 바로 지운다(soft delete 없음).

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users. 사용자당 하나 |
| github_user_id | bigint | | | 인증한 계정 번호 |
| login | varchar(39) | | | 인증한 GitHub 아이디 |
| access_token_encrypted | text | | | 암호화한 접근 토큰 |
| expires_at | timestamptz | | | 인증하고 30분 뒤 |
| created_at | timestamptz | | | |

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
| eligibility | text[] | | | 참가 대상. `누구나`, `일반인`, `대학생`, `대학원생`, `고등학생`, `중학생`, `청소년`, `기타`. 기본 빈 배열 |
| field_raw | text | | O | 분야 원문(공모아뷰 표기) |
| field | text[] | | | 분야. `웹`, `모바일`, `AI/데이터`, `게임`, `기타`. 규칙으로 분류한다. 기본 빈 배열 |
| region_raw | text | | O | 지역 원문 |
| region | text | | O | 시·도 17곳 짧은 이름 또는 `전국`. 모르면 NULL |
| activity_period | text | | O | 활동 기간. 원문 그대로 |
| prize | text | | O | 혜택·상금. 원문 그대로 |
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

지표마다 테이블을 둔다. 같은 날짜를 다시 집계하면 같은 행을 덮어쓰도록 설계했다. **집계 작업은 아직 없어서 테이블이 비어 있다.**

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

## 기능별 사용 테이블

| 기능 | 테이블 |
|---|---|
| M01 회원가입·로그인 | users, mattermost_verifications, refresh_tokens |
| M02 프로필 | profiles, profile_projects, profile_technologies, technologies, technology_aliases |
| M03 참여 상태 | profiles |
| M04 모집글 | recruitment_posts, recruitment_post_technologies |
| M05 팀 탐색 | recruitment_posts, recruitment_post_technologies |
| M06 교육생 탐색 | users, profiles, profile_technologies |
| M07 Mattermost 연동 | users, notification_logs |
| M08 공모전 수집 | contest_raw_items, collection_runs |
| M09 데이터 가공 | contests, contest_technologies |
| M10 GitHub 연동 | github_accounts, github_authorizations, github_raw_items, github_repositories, github_repository_technologies, github_daily_contributions, collection_runs |
| M11 공모전 탐색 | contests, contest_technologies |
| M12 공모전 기반 모집 | recruitment_posts(contest_id), contests |
| M13 팀원 추천 | recommendation_requests, recommendation_items, profiles, github_repositories |
| M14 탐색 Agent | agent_conversations, agent_messages, recommendation_requests |
| M15 실시간 처리 | chat_messages, character_positions |
| M16 저장·검색 | 원천·가공 테이블. 색인과 장기 보관은 별도 문서 |
| M17 일반 웹 | 전용 테이블 없음. 웹 화면은 인증과 공모전만 |
| S01 메타버스 | characters, character_positions |
| S02 캐릭터 | characters, character_positions |
| 상점 | point_transactions, characters. 상품 목록과 가격은 정적 설정 |
| 공부 모드 | study_sessions, point_transactions |
| 카페 음료 주문 | drink_orders, point_transactions |
| 가챠 | gacha_ticket_grants, gacha_pulls, gacha_draws, point_transactions, characters. 확률과 뽑는 값, 상품 등급은 정적 설정 |
| S03 실시간 동기화 | character_positions. 접속 상태는 실시간 서버 메모리 |
| S04 시설 상호작용 | 시설 목록은 정적 설정 |
| S05 사용자 상호작용 | profiles, notification_logs, activity_events |
| S06 실시간 채팅 | chat_messages |
| S07 팀 추천 | recommendation_requests, recommendation_items |
| S08 공모전 추천 | recommendation_requests, recommendation_items |
| S09 Mattermost 알림 | notification_logs |

## 가정

결정 질문 없이 채운 항목이다. 틀리면 고친다.

1. 희망 직무, 관심 분야, 모집 직무는 자유 입력 문자열을 여러 개 담는 `text[]`다.
2. 연결 테이블(`*_technologies`, `technology_aliases`)은 soft delete 대상이 아니다. 목록을 고치면 행을 지우고 다시 넣는다.
3. 사용자당 GitHub 계정은 1개다. OAuth로 인증한 계정의 공개 정보만 수집한다. 접근 토큰은 암호화해 저장한다(D456).
4. RSS 최신 목록에서 빠진 공모전은 지우지 않는다.
5. 채팅은 같은 채널에만 보인다. 맵은 가리지 않는다. 1:1 대화는 없다.
6. 활동 로그 종류는 로그인, 그리고 공모전·모집글·교육생의 조회와 검색이다.
7. 일별 집계의 날짜는 한국 시간 기준이다.
