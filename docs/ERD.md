# ERD

결정 기록: [DECISIONS.md](DECISIONS.md)

## 공통 규칙

| 항목 | 규칙 |
|---|---|
| PK | `id uuid`, 기본값 `gen_random_uuid()`. 아래 표에서는 생략 |
| 시각 | `timestamptz` |
| 상태값 | `varchar`. 검증은 애플리케이션, DB `CHECK` 없음 |
| 삭제 | soft delete(`deleted_at`). 연결 테이블은 행 삭제 |
| 색인 동기화 | 1분 배치, `updated_at` 기준. 하위 항목이 바뀌면 부모 행도 갱신. `deleted_at` 행은 색인에서 삭제 |
| 벡터 | Elasticsearch에만 저장 |
| 팀 테이블 | 없음(D196) |
| 스키마 변경 | Django Migration |
| NULL 열 | `O` 허용, 빈칸 NOT NULL |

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
    users ||--o{ popularity_votes : "준 인기도, 받은 인기도"
    profiles ||--o{ profile_projects : "프로젝트 경험"
    profiles ||--o{ profile_technologies : "보유 기술"
    technologies ||--o{ profile_technologies : ""
    technologies ||--o{ technology_aliases : "별칭"
    users {
        uuid id PK
        varchar login_id UK
        varchar nickname UK
        varchar mattermost_user_id UK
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
        varchar session_token_hash UK
    }
    profiles {
        uuid id PK
        uuid user_id FK, UK
        uuid photo_key UK
    }
    popularity_votes {
        uuid id PK
        uuid voter_id FK
        uuid target_id FK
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
| nickname | varchar(30) | UK | O | 화면 표시 이름. 가입하거나 다시 가입하면 NULL이고 아바타 생성 화면에서 정한다 |
| nickname_change_count | smallint | | | 닉네임을 바꾼 횟수. 아바타를 만들 때 정한 것은 세지 않는다. 기본값 0 |
| mattermost_user_id | varchar(26) | UK | O | 슬래시 커맨드 인증 시 Mattermost가 넘겨준 고유 ID. 이전 가입 계정은 재설정 전까지 NULL |
| mattermost_username | varchar(64) | UK | | DM 대상이자 교육생 식별 |
| mattermost_verified_at | timestamptz | | | 인증 시각 |
| privacy_consented_at | timestamptz | | | 개인정보 수집에 동의한 시각 |
| is_staff | boolean | | | 관리자 여부 |
| last_login | timestamptz | | O | |
| failed_login_count | smallint | | | 연속으로 틀린 횟수. 기본값 0 |
| locked_until | timestamptz | | O | 로그인 차단 종료 시각 |
| session_id | uuid | | O | 지금 유효한 로그인의 번호. 로그인하거나 가입할 때마다 바뀐다. 이 컬럼이 생긴 뒤 로그인한 적이 없으면 NULL |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 탈퇴 시각. 재가입 시 같은 행 재사용 |

#### refresh_tokens

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| session_id | uuid | | O | 이 토큰이 나온 로그인의 번호. 재발급해도 같다. `users.session_id`와 다르면 밀려난 로그인이다 |
| token_hash | varchar(128) | UK | | 재발급 토큰의 해시 |
| expires_at | timestamptz | | | |
| revoked_at | timestamptz | | O | 폐기 시각(교체, 로그아웃, 새 로그인, 탈퇴, 비밀번호 재설정) |
| created_at | timestamptz | | | |

#### mattermost_verifications

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| mattermost_user_id | varchar(26) | | O | 슬래시 커맨드로 인증된 Mattermost 사용자 ID |
| mattermost_username | varchar(64) | | O | 슬래시 커맨드로 인증된 Mattermost 아이디. 인증 전 NULL |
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
| study_minutes | integer | | | 끝난 공부의 총합(분). 공부 종료 때 더한다. 기본 0 |
| desired_roles | text[] | | | 희망 직무. 선택지는 `config/choices.json`, API는 자유 문자열 |
| interest_domains | text[] | | | 관심 분야. 선택지는 `config/choices.json`, API는 자유 문자열 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

#### popularity_votes

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| voter_id | uuid | FK | | users. 누른 사람 |
| target_id | uuid | FK | | users. 받은 사람. 누른 사람과 같을 수 없다(CHECK) |
| value | smallint | | | `1`, `-1`(CHECK) |
| created_at | timestamptz | | | 누른 시각. 30분 제한의 기준 |

인덱스: `(voter_id, created_at DESC)`, `(target_id)`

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
| external_url | text | | O | 직접 입력한 대회 주소. `contest_id`와 배타 |
| kind | varchar(20) | | | `CONTEST`, `HACKATHON`, `PROJECT`, `OTHER`. 앞의 둘은 `contest_id`나 `external_url` 중 하나 필수 |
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
| receipt_status | varchar(20) | | O | 확인 DM 결과. `SENT`, `FAILED`, 미발송·미기록 NULL |
| receipt_error_message | text | | O | 확인 DM이 실패한 이유 |
| created_at | timestamptz | | | |

부분 UNIQUE (`kind = 'CONTACT'`, `status <> 'FAILED'`)

- `(sender_id, recruitment_post_id)`
- `(sender_id, recipient_id)`: `recruitment_post_id IS NULL`

### A-3. 메타버스

```mermaid
erDiagram
    users ||--o| characters : "외형"
    users ||--o| character_positions : "마지막 위치"
    users ||--o{ pets : "가진 펫"
    pets |o--o{ characters : "데리고 다니는 펫"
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
        uuid active_pet_id FK
    }
    pets {
        uuid id PK
        uuid user_id FK, UK
        varchar pet_key UK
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
        uuid user_id FK, UK
        varchar kind UK
        varchar grant_key UK
    }
    gacha_pulls {
        uuid id PK
        uuid user_id FK
    }
    gacha_draws {
        uuid id PK
        uuid pull_id FK, UK
        smallint position UK
    }
```

#### characters

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| avatar_key | varchar(50) | | | 캐릭터 리소스 이름 |
| skin_color | varchar(7) | | | 피부색. `#rrggbb` 소문자. 몸 그림에 그려진 색은 `#dea57c` |
| outfit | jsonb | | | 부위별 옷 이름, 머리색, 노트북 이름(`laptop`), 탈것 이름(`vehicle`), 탈것 색(`vehicle_color`), 타는 중인지(`riding`). 기본값 `{}`. 값이 없으면 기본 노트북, 탈것 없음, 원래 색. `riding`이 없으면 탈것이 있을 때 타는 중 |
| pending_guides | jsonb | | | 남은 튜토리얼. `MOVE`, `BOARD`, `STUDY`. 기본값 `[]`, 캐릭터 생성 시 셋 모두 |
| active_pet_id | uuid | FK | O | 데리고 다니는 펫. pets. 집에 두면 NULL |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |

#### pets

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| pet_key | varchar(50) | | | 펫 이름표. `config/items.json`의 `pet/` 뒤 |
| nickname | varchar(30) | | O | 붙인 이름. 중복 허용. 없으면 NULL |
| created_at | timestamptz | | | 사거나 뽑은 시각 |
| updated_at | timestamptz | | | |

UNIQUE: `(user_id, pet_key)`

- 상품 구매와 뽑기에서 `point_transactions`와 같은 트랜잭션으로 만든다
- `config/items.json`에서 빠진 펫은 행을 남기고 조회에서만 뺀다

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

부분 UNIQUE: `(user_id)`, `ended_at IS NULL AND discarded_at IS NULL`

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

- 잔액: `amount`의 합
- 부분 UNIQUE: `(user_id, item_key)`, `item_key IS NOT NULL`

#### drink_orders

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| drink_key | varchar(50) | | | 주문한 음료의 설정 키 |
| effect_starts_at | timestamptz | | O | 효과 시작. 같은 음료가 남아 있으면 그 음료가 끝나는 때. 효과가 생기기 전 주문은 비어 있다 |
| effect_ends_at | timestamptz | | O | 효과 끝. 다른 음료로 바꾸면 바꾼 때로 당긴다 |
| created_at | timestamptz | | | |

#### gacha_ticket_grants

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK | | users |
| kind | varchar(20) | | | `DAILY`(매일 주는 티켓), `EVENT`(이벤트) |
| grant_key | varchar(50) | | | `DAILY`는 받은 날(한국 시간), `EVENT`는 `config/gacha.json`의 `event_key` |
| ticket_count | smallint | | | 받은 장수 |
| remaining | smallint | | | 남은 장수. 0 이상, `ticket_count` 이하(CHECK) |
| created_at | timestamptz | | | |

UNIQUE: `(user_id, kind, grant_key)`

#### gacha_pulls

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| id | uuid | PK | | 화면에서 생성 |
| user_id | uuid | FK | | users |
| draw_count | smallint | | | 뽑은 장수. 1 또는 10 |
| paid_with | varchar(20) | | | 낸 것. `TICKET`, `POINT` |
| created_at | timestamptz | | | |

#### gacha_draws

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| pull_id | uuid | FK | | gacha_pulls |
| position | smallint | | | 뽑은 순서. 0부터 |
| grade | varchar(20) | | | 나온 등급. `COMMON`, `RARE`, `EPIC`, `LEGENDARY` |
| item_key | varchar(80) | | | 나온 상품. `config/items.json`의 키 |
| is_duplicate | boolean | | | 이미 가진 상품이라 꽝인지 |

UNIQUE: `(pull_id, position)`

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
| match_type | varchar(10) | | O | 팀원 추천 전용. `EXACT`(조건 일치), `SIMILAR`(유사) |
| score | double precision | | | |
| reason | text | | | 추천 이유 |
| evidence | jsonb | | | 근거(출처 종류, 출처 ID, 발췌) |
| target_user_id | uuid | FK | O | 셋 중 하나만. 앱에서 검증 |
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
| id | uuid | PK | | 이벤트 ID. Django에서 생성 |
| user_id | uuid | FK | | users |
| kind | varchar(20) | | | 아래 표 |
| mode | varchar(20) | | | `WEB`, `METAVERSE` |
| occurred_at | timestamptz | | | 발생 시각 |
| target_id | uuid | | O | 조회한 대상. `kind`별 대상이 달라 FK 없음 |
| keyword | varchar(100) | | O | 검색어 |
| result_count | integer | | O | 검색 결과 수 |

| kind | 기록하는 때 | 채우는 컬럼 |
|---|---|---|
| `LOGIN` | 아이디·비밀번호 로그인. 자동 로그인, 토큰 재발급 제외 | |
| `CONTEST_VIEW`, `POST_VIEW`, `STUDENT_VIEW` | 상세 조회가 성공했을 때 | target_id |
| `CONTEST_SEARCH`, `POST_SEARCH`, `STUDENT_SEARCH` | 검색어가 있는 목록 조회 성공. 조건만 고른 조회 제외 | keyword, result_count |

- 인덱스: `(kind, occurred_at)`
- 중복 검색: 30초 이내 제외(D513)
- 보관: 7일(D515)

## B. 외부 원천(raw)

원본 응답 JSONB, 재수집 시 덮어쓰기(upsert)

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

| 컬럼 | 타입 | 키 | NULL | 설명 |
|---|---|---|---|---|
| user_id | uuid | FK, UK | | users |
| login | varchar(39) | | | 인증한 GitHub 아이디 |
| github_user_id | bigint | UK | O | 연동 확정 시 저장, 해제 시 NULL |
| access_token_encrypted | text | | O | 암호화한 접근 토큰(D456). 해제 시 NULL |
| consented_at | timestamptz | | | 수집 동의 시각 |
| last_synced_at | timestamptz | | O | 마지막 수집 성공 |
| created_at | timestamptz | | | |
| updated_at | timestamptz | | | |
| deleted_at | timestamptz | | O | 연동 해제 |

#### github_authorizations

확정·만료 시 행 삭제(D453)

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
| source_url | text | | | RSS `link`. 주최기관 공고 URL 아님 |
| source_category | varchar(100) | | O | RSS `category` |
| source_description | text | | O | RSS `description`. 발췌문 가능 |
| source_published_at | timestamptz | | O | RSS `pubDate` |
| kind | varchar(20) | | O | 분류 결과. `CONTEST`, `HACKATHON`, `EVENT`, `OTHER` |
| is_dev_related | boolean | | O | 개발 관련 여부 |
| summary | text | | O | 요약 |
| organizer | text | | O | 주최. `description`에서 추출 |
| apply_starts_on | date | | O | 접수 시작일 |
| apply_ends_on | date | | O | 접수 마감일 |
| eligibility | text[] | | | 참가 대상. `누구나`, `일반인`, `대학생`, `대학원생`, `고등학생`, `중학생`, `청소년`, `기타`. 기본 빈 배열 |
| field_raw | text | | O | 분야 원문(공모아뷰 표기) |
| field | text[] | | | 분야. `웹`, `모바일`, `AI/데이터`, `게임`, `기타`. 규칙 기반 분류. 기본 빈 배열 |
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

집계 작업 미구현, 빈 테이블. 날짜는 한국 시간 기준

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
| M07 Mattermost 연락·알림 | users, notification_logs |
| M08 공모전 수집 | contest_raw_items, collection_runs |
| M09 데이터 가공 | contests, contest_technologies |
| M10 GitHub 연동 | github_accounts, github_authorizations, github_raw_items, github_repositories, github_repository_technologies, github_daily_contributions, collection_runs |
| M11 공모전 탐색 | contests, contest_technologies |
| M12 공모전 기반 모집 | recruitment_posts(contest_id), contests |
| M13 팀원 추천 | recommendation_requests, recommendation_items, profiles, github_repositories |
| M14 탐색 Agent | agent_conversations, agent_messages, recommendation_requests |
| M15 실시간 처리 | chat_messages, character_positions |
| M16 저장·검색 | 원천·가공 테이블. 색인과 장기 보관은 별도 문서 |
| M17 랜딩 페이지 | 전용 테이블 없음 |
| M18 메타버스 | characters, character_positions, pets |
| M19 캐릭터 | characters, character_positions |
| M20 실시간 동기화 | character_positions. 접속 상태는 실시간 서버 메모리 |
| M21 시설 상호작용 | 시설 목록은 정적 설정 |
| S05 사용자 상호작용 | profiles, popularity_votes, notification_logs, activity_events |
| S06 실시간 채팅 | chat_messages |
| S07 팀 추천 | recommendation_requests, recommendation_items |
| S08 공모전 추천 | recommendation_requests, recommendation_items |
| C04 공부 모드·포인트 | study_sessions, point_transactions, profiles |
| C05 상점 | point_transactions, characters, pets. 상품 목록과 가격은 정적 설정 |
| C06 뽑기 | gacha_ticket_grants, gacha_pulls, gacha_draws, point_transactions, characters, pets. 확률과 뽑는 값, 상품 등급은 정적 설정 |
| C07 온보딩·튜토리얼 | profiles, characters |
| 카페 음료 주문 | drink_orders, point_transactions |
