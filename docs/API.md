# API 명세

화면과 실시간 서버가 쓰는 REST API의 계약이다. 결정 이유는 [DECISIONS.md](DECISIONS.md), 테이블은 [ERD.md](ERD.md)에 있다. 요청과 응답의 형식은 [src/shared](../src/shared/README.md)의 JSON Schema가 기준이다.

## 공통 규칙

### 주소와 형식

- 화면용 API는 `/api/v1`, 내부 API는 `/internal/v1`로 시작한다.
- 화면은 Nginx를 거쳐 화면과 같은 주소로 부른다. 내부 API는 이 주소로 열지 않는다. 실행 방법은 [DEVELOPMENT.md](DEVELOPMENT.md)에 있다.
- 필드 이름은 `snake_case`다.
- ID는 UUID 문자열이다.
- 시각은 시간대를 포함한 ISO 8601(`2026-12-15T14:30:00+09:00`), 날짜는 `YYYY-MM-DD`다.
- 요청과 응답 본문은 JSON이다. Agent 메시지 응답만 스트리밍이다.

### 응답 봉투

모든 JSON 응답은 `data`, `error`, `meta`를 가진다.

```json
{"data": {"status": "ok"}, "error": null, "meta": {}}
```

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"headcount": ["1 이상이어야 합니다."]}}, "meta": {}}
```

- `fields`는 입력값 오류일 때만 있다.
- 결과가 없는 목록은 `200`과 빈 배열이다.

### 상태 코드

| 코드 | 쓰는 때 |
|---|---|
| 200 | 조회, 수정, 삭제 성공 |
| 201 | 생성 성공 |
| 400 | 잘못된 요청 |
| 401 | 로그인 필요, 출입증 만료 |
| 403 | 권한 없음, CSRF 확인 실패 |
| 404 | 없는 데이터, 삭제된 데이터 |
| 409 | 현재 상태와 충돌 |
| 429 | 너무 잦은 요청 |
| 503 | DB, 검색, AI, Mattermost 장애 |

### 공통 오류

아래 오류는 각 API의 오류 목록에서 다시 적지 않는다.

| code | 상태 | 화면의 처리 |
|---|---|---|
| VALIDATION_ERROR | 400 | `fields`를 입력칸에 표시 |
| AUTH_REQUIRED | 401 | 재발급 후 한 번 다시 시도, 실패하면 로그인 화면 |
| CSRF_FAILED | 403 | CSRF 토큰을 다시 받고 재시도 |
| FORBIDDEN | 403 | 권한 안내 |
| NOT_FOUND | 404 | 없는 항목 안내 |
| SEARCH_UNAVAILABLE | 503 | 검색 장애 안내 |
| AI_UNAVAILABLE | 503 | AI 장애 안내 |

### 인증

- 로그인하면 쿠키 두 개를 받는다. 둘 다 `HttpOnly`, `SameSite=Lax`이고 운영에서는 `Secure`다.

| 쿠키 | 수명 | Path |
|---|---|---|
| `access_token` (JWT) | 5분 | `/` |
| `refresh_token` | 14일 | `/api/v1/auth` |

- 재발급할 때마다 재발급 토큰을 새로 바꾼다. 바뀌기 전 토큰을 다시 쓰면 `401 REFRESH_INVALID`다.
- CSRF 방어는 Django CSRF 토큰이다. `GET /api/v1/auth/csrf-token`으로 토큰을 받고, `POST`·`PUT`·`PATCH`·`DELETE`에는 `X-CSRFToken` 헤더에 그 값을 보낸다. 토큰은 응답 본문과 `csrftoken` 쿠키로 함께 준다.
- CSRF 발급, 가입, 로그인, 재발급, 비밀번호 재설정, 상태 확인을 뺀 모든 화면용 API는 로그인이 필요하다.

### 화면 모드 헤더

`X-Client-Mode: WEB` 또는 `METAVERSE`. 활동 로그의 `mode`에 쓴다. 없으면 `WEB`이다.

### 페이지 나누기

offset 방식. 검색과 관리 목록에 쓴다. `?page=1&size=20`

```json
{"data": {"items": []}, "error": null, "meta": {"page": 1, "size": 20, "total": 0}}
```

cursor 방식. 채팅 기록과 Agent 메시지에 쓴다. 최신 것부터 준다. `?size=50&before=<next_cursor>`

```json
{"data": {"items": []}, "error": null, "meta": {"next_cursor": null}}
```

### 읽는 저장소와 최신성

| 표기 | 최신성 |
|---|---|
| PG | 저장 직후 반영 |
| ES | Airflow 배치가 1분마다 바뀐 것만 옮긴다. 최대 약 1분 늦다 |
| 일별 | 하루 1번 집계 |
| 수집 | 매일 03:00(한국 시간)에 모두 수집한다. 연동하거나 아이디를 바꾸면 바로 수집을 요청한다 |

- Elasticsearch가 죽어도 저장은 된다. 검색 API만 `503 SEARCH_UNAVAILABLE`이다.
- 배치는 `updated_at`이 바뀐 행을 옮긴다. 연결 행, 하위 항목, 팀원 수가 바뀌면 부모 행의 `updated_at`을 갱신한다.
- `deleted_at`이 있는 행은 색인에서 지운다.
- 색인 이름은 `students`, `recruitment_posts`, `contests`다. 매핑은 별도 작업이다.

## 화면용 API 목록

| 기능 | 메서드 | 경로 | 읽는 곳 |
|---|---|---|---|
| M01 | GET | `/api/v1/auth/csrf-token` | 없음 |
| M01 | POST | `/api/v1/auth/signup-codes` | PG, Mattermost |
| M01 | POST | `/api/v1/auth/accounts` | PG |
| M01 | POST | `/api/v1/auth/sessions` | PG |
| M01 | POST | `/api/v1/auth/tokens` | PG |
| M01 | DELETE | `/api/v1/auth/sessions/current` | PG |
| M01 | POST | `/api/v1/auth/password-reset-codes` | PG, Mattermost |
| M01 | POST | `/api/v1/auth/password-resets` | PG |
| M01 | GET | `/api/v1/me` | PG |
| M01 | DELETE | `/api/v1/me` | PG |
| M02 | GET | `/api/v1/me/profile` | PG |
| M02 | PUT | `/api/v1/me/profile` | PG |
| M03 | PATCH | `/api/v1/me/profile` | PG |
| M02 | PUT | `/api/v1/me/onboarding` | PG, GitHub |
| M02 | POST | `/api/v1/me/profile/projects` | PG |
| M02 | PUT | `/api/v1/me/profile/projects/{project_id}` | PG |
| M02 | DELETE | `/api/v1/me/profile/projects/{project_id}` | PG |
| M02 | GET | `/api/v1/technologies` | PG |
| M05, M06 | GET | `/api/v1/choices` | ES |
| M06 | GET | `/api/v1/students` | ES |
| M06 | GET | `/api/v1/students/{user_id}` | PG, 수집 |
| M05 | GET | `/api/v1/recruitment-posts` | ES |
| M04, M15 | POST | `/api/v1/recruitment-posts` | PG |
| M04 | GET | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | PUT | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | PATCH | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | DELETE | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | GET | `/api/v1/me/recruitment-posts` | PG |
| M07 | POST | `/api/v1/recruitment-posts/{post_id}/join-requests` | PG |
| M09 | GET | `/api/v1/recruitment-posts/{post_id}/join-requests` | PG |
| M09 | GET | `/api/v1/me/join-requests` | PG |
| M09 | PATCH | `/api/v1/join-requests/{request_id}` | PG |
| M08, S06 | POST | `/api/v1/recruitment-posts/{post_id}/join-proposals` | PG |
| M09 | GET | `/api/v1/recruitment-posts/{post_id}/join-proposals` | PG |
| M09 | GET | `/api/v1/me/join-proposals` | PG |
| M09 | PATCH | `/api/v1/join-proposals/{proposal_id}` | PG |
| M10 | POST | `/api/v1/recruitment-posts/{post_id}/contacts` | PG, Mattermost |
| M10 | POST | `/api/v1/students/{user_id}/contacts` | PG, Mattermost |
| M14 | GET | `/api/v1/contests` | ES |
| M14 | GET | `/api/v1/contests/{contest_id}` | PG |
| M13 | GET | `/api/v1/me/github` | PG, 수집 |
| M13 | PUT | `/api/v1/me/github` | PG |
| M13 | DELETE | `/api/v1/me/github` | PG |
| M16, S09, S10 | POST | `/api/v1/recommendations` | PG, ES, AI |
| M16 | GET | `/api/v1/recommendations/{recommendation_id}` | PG |
| M17 | GET | `/api/v1/agent/conversations` | PG |
| M17 | POST | `/api/v1/agent/conversations` | PG |
| M17 | DELETE | `/api/v1/agent/conversations/{conversation_id}` | PG |
| M17 | GET | `/api/v1/agent/conversations/{conversation_id}/messages` | PG |
| M17 | POST | `/api/v1/agent/conversations/{conversation_id}/messages` | PG, ES, AI |
| S03 | GET | `/api/v1/me/character` | PG |
| S03 | PUT | `/api/v1/me/character` | PG |
| 상점 | GET | `/api/v1/me/items` | PG |
| 상점 | POST | `/api/v1/me/items` | PG |
| 공부 모드 | POST | `/api/v1/me/study-sessions` | PG |
| 공부 모드 | PATCH | `/api/v1/me/study-sessions/{session_id}` | PG |
| S01, S04 | POST | `/api/v1/realtime/tickets` | PG |
| S04 | GET | `/channels` (실시간 서버) | 실시간 서버 메모리 |
| S07 | GET | `/api/v1/chat-messages` | PG |
| S02 | POST | `/api/v1/events/mode-switches` | PG |
| S05 | POST | `/api/v1/events/facility-interactions` | PG |
| S12 | GET | `/api/v1/stats/technologies` | 일별 |
| S12 | GET | `/api/v1/stats/recruitment` | 일별 |
| S12 | GET | `/api/v1/stats/matching` | 일별 |
| 운영 | GET | `/api/v1/health` | PG |

M10과 S11의 요청·제안 알림은 요청·제안 API 안에서 처리한다. M11, M12, M18~M20은 수집·가공 작업이라 화면 API가 없다. M21은 이 API 전체를 쓰는 웹 화면이다.

## 1. 인증·계정

### `GET /api/v1/auth/csrf-token`

CSRF 토큰을 본문과 `csrftoken` 쿠키로 내려준다.

```json
{"data": {"csrf_token": "Qm9rZW4tZXhhbXBsZS12YWx1ZQ"}, "error": null, "meta": {}}
```

오류: `503 SERVICE_UNAVAILABLE`

```json
{"data": null, "error": {"code": "SERVICE_UNAVAILABLE", "message": "잠시 후 다시 시도해 주세요."}, "meta": {}}
```

### `POST /api/v1/auth/signup-codes`

Mattermost DM으로 가입 코드를 보낸다. 코드는 5분 동안 유효하고 60초 뒤에 다시 요청할 수 있다. DM 발송이 실패하면 요청도 실패한다.

DM은 웹훅으로 보낸다. 웹훅이 400·404로 답하면 `MATTERMOST_USER_NOT_FOUND`, 그 밖의 오류와 5초 시간 초과와 웹훅 주소 없음은 `MATTERMOST_UNAVAILABLE`이다. username은 앞뒤 공백과 앞의 `@`를 떼고 소문자로 바꿔 쓴다.

```json
{"mattermost_username": "kim_backend"}
```

응답 `201`

```json
{"data": {"expires_in": 300, "resend_after": 60}, "error": null, "meta": {}}
```

오류: `400 MATTERMOST_USER_NOT_FOUND`, `409 ALREADY_REGISTERED`, `429 TOO_MANY_REQUESTS`, `503 MATTERMOST_UNAVAILABLE`

```json
{"data": null, "error": {"code": "MATTERMOST_UNAVAILABLE", "message": "Mattermost에 연결할 수 없습니다."}, "meta": {}}
```

### `POST /api/v1/auth/accounts`

코드를 확인하고 계정을 만든 뒤 바로 로그인한다. 탈퇴한 교육생이 다시 가입하면 옛 계정을 되살린다.

```json
{"mattermost_username": "kim_backend", "code": "482913", "login_id": "apikim", "password": "correct-horse-battery", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "privacy_consent": true}
```

`privacy_consent`가 `true`가 아니면 `400 VALIDATION_ERROR`다. 동의한 시각을 사용자에 남긴다.

닉네임은 받지 않는다. 처음 닉네임은 `mattermost_username`(30자를 넘으면 앞 30자)이고, 인게임에서 바꿀 수 있게 할 예정이다.

`campus`, `cohort`, `class_no`는 선택이다. 빼거나 `null`을 보내면 비운다. 값은 `src/shared/config/affiliations.json`의 목록에 있어야 하고, 아니면 `400 VALIDATION_ERROR`다. 본인이 직접 입력하는 값이라 서버가 사실인지 확인하지 않는다.

가입할 때 프로필도 같이 만든다. `participation_status`는 `SEEKING`으로 시작한다. 되살린 계정은 프로필의 세 값을 이번 입력으로 바꾼다.

응답 `201` + 인증 쿠키

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "login_id": "apikim", "nickname": "api_kim"}, "error": null, "meta": {}}
```

오류: `400 INVALID_CODE`, `400 CODE_EXPIRED`, `409 LOGIN_ID_TAKEN`, `409 NICKNAME_TAKEN`(같은 이름을 이미 다른 사용자가 닉네임으로 씀), `409 ALREADY_REGISTERED`, `429 TOO_MANY_ATTEMPTS`(5회 틀림)

```json
{"data": null, "error": {"code": "INVALID_CODE", "message": "인증 코드가 맞지 않습니다."}, "meta": {}}
```

### `POST /api/v1/auth/sessions`

5번 연속 틀리면 그 계정의 로그인을 5분 동안 막는다. 성공하거나 비밀번호를 재설정하면 횟수와 차단이 풀린다.

```json
{"login_id": "apikim", "password": "correct-horse-battery"}
```

응답 `200` + 인증 쿠키

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "login_id": "apikim", "nickname": "api_kim"}, "error": null, "meta": {}}
```

오류: `401 INVALID_CREDENTIALS`, `429 TOO_MANY_ATTEMPTS`(차단 중)

```json
{"data": null, "error": {"code": "INVALID_CREDENTIALS", "message": "아이디 또는 비밀번호가 맞지 않습니다."}, "meta": {}}
```

### `POST /api/v1/auth/tokens`

본문 없이 `refresh_token` 쿠키로 요청한다. 새 쿠키 두 개를 내려주고 옛 재발급 토큰은 폐기한다.

이미 폐기된 재발급 토큰이 다시 오면 그 사용자의 재발급 토큰을 모두 폐기하고 쿠키를 지운다. 재발급 요청이 겹치는 경우는 화면이 하나로 묶는다.

응답 `200` + 인증 쿠키

```json
{"data": null, "error": null, "meta": {}}
```

오류: `401 REFRESH_INVALID`(만료, 폐기, 재사용)

```json
{"data": null, "error": {"code": "REFRESH_INVALID", "message": "다시 로그인해 주세요."}, "meta": {}}
```

### `DELETE /api/v1/auth/sessions/current`

재발급 토큰을 폐기하고 쿠키를 지운다.

```json
{"data": null, "error": null, "meta": {}}
```

오류: `403 CSRF_FAILED`

```json
{"data": null, "error": {"code": "CSRF_FAILED", "message": "페이지를 새로 고친 뒤 다시 시도해 주세요."}, "meta": {}}
```

### `POST /api/v1/auth/password-reset-codes`

```json
{"mattermost_username": "kim_backend"}
```

응답 `201`

```json
{"data": {"expires_in": 300, "resend_after": 60}, "error": null, "meta": {}}
```

오류: `400 ACCOUNT_NOT_FOUND`, `429 TOO_MANY_REQUESTS`, `503 MATTERMOST_UNAVAILABLE`

```json
{"data": null, "error": {"code": "ACCOUNT_NOT_FOUND", "message": "가입한 계정이 없습니다."}, "meta": {}}
```

### `POST /api/v1/auth/password-resets`

비밀번호를 바꾸고 그 계정의 재발급 토큰을 모두 폐기한다.

```json
{"mattermost_username": "kim_backend", "code": "105772", "new_password": "staple-battery-horse"}
```

응답 `200`

```json
{"data": null, "error": null, "meta": {}}
```

오류: `400 INVALID_CODE`, `400 CODE_EXPIRED`, `429 TOO_MANY_ATTEMPTS`

```json
{"data": null, "error": {"code": "CODE_EXPIRED", "message": "인증 코드가 만료되었습니다."}, "meta": {}}
```

### `GET /api/v1/me`

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "login_id": "apikim", "nickname": "api_kim", "mattermost_username": "kim_backend", "is_staff": false, "has_profile": true, "needs_onboarding": false, "has_character": true}, "error": null, "meta": {}}
```

`needs_onboarding`는 프로필이 있고 `onboarded_at`이 비어 있을 때 `true`다. 화면은 이 값이 `true`면 어느 화면에서든 `/onboarding`으로 보낸다.

오류: `401 AUTH_REQUIRED`

```json
{"data": null, "error": {"code": "AUTH_REQUIRED", "message": "로그인이 필요합니다."}, "meta": {}}
```

### `DELETE /api/v1/me`

탈퇴한다. 계정은 soft delete하고 재발급 토큰을 모두 폐기한다. 남은 모집글, 요청, 제안은 그대로 둔다. 탈퇴자가 걸린 대기 건의 수락과 탈퇴자의 글에 보내는 새 요청도 막지 않는다.

탈퇴자는 모든 응답에서 `nickname`이 `탈퇴한 사용자`, `mattermost_username`이 `null`이다. 검색 색인의 작성자 표시도 바뀌도록 그 사람 모집글의 `updated_at`을 갱신한다.

```json
{"password": "correct-horse-battery"}
```

응답 `200`

```json
{"data": null, "error": null, "meta": {}}
```

오류: `400 INVALID_CREDENTIALS`

```json
{"data": null, "error": {"code": "INVALID_CREDENTIALS", "message": "비밀번호가 맞지 않습니다."}, "meta": {}}
```

## 2. 프로필·기술

`participation_status`: `SEEKING`(팀 구하는 중), `IN_TEAM`(팀 있음), `NOT_SEEKING`(구하지 않음)

### `GET /api/v1/me/profile`

```json
{"data": {
  "user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f",
  "introduction": "API 설계를 좋아합니다.",
  "participation_status": "SEEKING",
  "campus": "DAEJEON",
  "cohort": 16,
  "class_no": 2,
  "desired_roles": ["백엔드"],
  "interest_domains": ["교육", "데이터"],
  "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}],
  "projects": [{"id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d", "title": "도서 추천 서비스", "description": "추천 API를 만들었습니다.", "role": "백엔드", "url": "https://github.com/example/books", "started_on": "2026-09-01", "ended_on": "2026-10-20"}],
  "updated_at": "2026-12-15T14:30:00+09:00"
}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`(프로필을 아직 만들지 않음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "프로필이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/profile`

프로필이 없으면 만들고 있으면 통째로 바꾼다. 새로 만들 때는 `onboarded_at`도 채운다. 프로젝트는 바꾸지 않는다.

- `campus`, `cohort`, `class_no`는 선택이다. **빼면 `null`로 비운다.** 화면은 `GET`으로 받은 값을 함께 보낸다.
- `introduction`은 1000자까지다. 빈 문자열은 `null`로 저장한다.
- `desired_roles`, `interest_domains`는 각각 10개, 하나에 50자까지다.
- `desired_roles`, `interest_domains`, `technology_ids`에서 겹치는 값은 하나만 남긴다.
- 내용이 같아도 저장하면 `updated_at`이 바뀐다.

글자 수와 개수는 임시값이고 서버만 검사한다. `src/shared`의 스키마에는 없다.

```json
{"introduction": "API 설계를 좋아합니다.", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}
```

응답 `200`: `GET /api/v1/me/profile`과 같은 형식.

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "introduction": "API 설계를 좋아합니다.", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}], "projects": [], "updated_at": "2026-12-15T14:30:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"technology_ids": ["없는 기술입니다."]}}, "meta": {}}
```

### `PATCH /api/v1/me/profile`

보낸 필드만 바꾼다. 팀 참여 상태 변경에 쓴다. 필드와 제한은 `PUT`과 같다. `technology_ids`를 보내면 목록을 통째로 바꾼다.

```json
{"participation_status": "IN_TEAM"}
```

`introduction`, `campus`, `cohort`, `class_no`는 `null`을 보내면 비운다. 소속이 `affiliations.json`의 목록에 없으면 `400 VALIDATION_ERROR`다.

```json
{"campus": "DAEJEON", "cohort": 17, "class_no": 4}
```

응답 `200`

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "introduction": "API 설계를 좋아합니다.", "participation_status": "IN_TEAM", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}], "projects": [], "updated_at": "2026-12-15T15:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "프로필이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/onboarding`

가입 직후 NPC 질문의 답을 한 번에 저장한다. 모든 필드가 선택이다. 보낸 필드만 반영하고, `{}`를 보내면 건너뛰기다. 성공하면 `onboarded_at`이 채워져 `needs_onboarding`이 `false`가 된다. 이미 채워져 있으면 그대로 둔다.

```json
{"github_login": "example-kim", "github_consent": true, "campus": "DAEJEON", "cohort": 17, "class_no": 3, "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}
```

- `github_login`은 GitHub에 실제로 있는지 서버가 확인한다. 확인은 DB 저장 전에 하며, 못 하면 아무것도 저장하지 않는다(fail-closed).
- `github_login`을 보내면 `github_consent: true`가 있어야 한다. 저장하면 `github_accounts`에 동의 시각과 함께 기록한다.
- `technology_ids`를 보내면 목록을 통째로 바꾼다. 빈 배열은 모두 비운다. 보내지 않으면 그대로 둔다.
- `campus`, `cohort`, `class_no`는 `affiliations.json`으로 검사한다.
- 소속, 기술, GitHub 가운데 하나라도 저장하면 프로필의 `updated_at`이 바뀐다.

응답 `200`: `GET /api/v1/me/profile`과 같은 형식.

오류

| code | 상태 | 뜻 |
|---|---|---|
| VALIDATION_ERROR | 400 | 형식 오류, 없는 기술, 목록에 없는 소속, 동의 없이 보낸 `github_login` |
| GITHUB_USER_NOT_FOUND | 400 | GitHub에 없는 아이디 |
| GITHUB_ALREADY_LINKED | 409 | 다른 사용자가 이미 연결한 GitHub 계정 |
| GITHUB_UNAVAILABLE | 503 | GitHub 장애, 호출 횟수 초과, 시간 초과 |
| NOT_FOUND | 404 | 프로필 없음 |

```json
{"data": null, "error": {"code": "GITHUB_USER_NOT_FOUND", "message": "GitHub에서 찾을 수 없는 아이디입니다."}, "meta": {}}
```

GitHub 계정의 주인이 맞는지는 확인하지 않는다. 남의 아이디를 적어도 막지 못한다.

### `POST /api/v1/me/profile/projects`

- `title`과 `description`은 필수다. `title`은 100자, `role`은 50자, `description`은 2000자까지다.
- `url`은 `http://`나 `https://`로 시작해야 한다.
- `ended_on`은 `started_on`보다 빠를 수 없다.
- 프로젝트를 만들거나 고치거나 지우면 프로필의 `updated_at`도 바뀐다.

```json
{"title": "도서 추천 서비스", "description": "추천 API를 만들었습니다.", "role": "백엔드", "url": "https://github.com/example/books", "started_on": "2026-09-01", "ended_on": "2026-10-20"}
```

응답 `201`

```json
{"data": {"id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d", "title": "도서 추천 서비스", "description": "추천 API를 만들었습니다.", "role": "백엔드", "url": "https://github.com/example/books", "started_on": "2026-09-01", "ended_on": "2026-10-20"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`(프로필 없음)

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"ended_on": ["시작일보다 빠릅니다."]}}, "meta": {}}
```

### `PUT /api/v1/me/profile/projects/{project_id}`

통째로 바꾼다. `role`, `url`, `started_on`, `ended_on`을 빼면 `null`로 비운다.

```json
{"title": "도서 추천 서비스", "description": "추천 API와 배치를 만들었습니다.", "role": "백엔드", "url": null, "started_on": "2026-09-01", "ended_on": null}
```

응답 `200`

```json
{"data": {"id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d", "title": "도서 추천 서비스", "description": "추천 API와 배치를 만들었습니다.", "role": "백엔드", "url": null, "started_on": "2026-09-01", "ended_on": null}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없거나 남의 것)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "프로젝트가 없습니다."}, "meta": {}}
```

### `DELETE /api/v1/me/profile/projects/{project_id}`

```json
{"data": null, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "프로젝트가 없습니다."}, "meta": {}}
```

### `GET /api/v1/technologies`

`?keyword=dj&page=1&size=20`. 이름과 별칭에서 찾는다. 사용자는 이 목록에서만 고른다.

현재 구현은 `keyword`와 페이지를 받지 않는다. 이름순 전체 목록을 `data` 배열로 준다. 아래 형식과 다르다.

```json
{"data": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}], "error": null, "meta": {}}
```

계약 형식:

```json
{"data": {"items": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"size": ["100 이하여야 합니다."]}}, "meta": {}}
```

### `GET /api/v1/choices`

게시판의 직무·관심 분야 선택지다. 저장된 값에서 모은다.

| 필드 | 모으는 곳 |
|---|---|
| `post_roles` | 모집글의 직무 |
| `student_roles` | 교육생의 희망 직무 |
| `interest_domains` | 교육생의 관심 분야 |

필드마다 많이 쓰인 순서로 최대 100개다.

```json
{"data": {"post_roles": ["프론트엔드", "백엔드"], "student_roles": ["백엔드"], "interest_domains": ["교육", "데이터"]}, "error": null, "meta": {}}
```

오류: `503 SEARCH_UNAVAILABLE`

## 3. 교육생 탐색

### `GET /api/v1/students`

| 쿼리 | 설명 |
|---|---|
| keyword | 닉네임, 소개, 프로젝트 |
| technology_ids | 쉼표로 여러 개 |
| participation_status | |
| desired_role | |
| interest_domain | |
| campus, cohort, class_no | `affiliations.json`에 있는 값. 목록에 없으면 `400 VALIDATION_ERROR` |
| sort | `latest`, `relevance`. 기본은 `keyword`가 있으면 `relevance`, 없으면 `latest` |
| page, size | |

- 검색하는 본인은 결과에서 뺀다.
- `technology_ids`는 하나라도 맞으면 나온다.
- `keyword`는 낱말이 모두 있어야 나온다. 낱말이 닉네임, 소개, 프로젝트에 나뉘어 있어도 된다.
- `latest`는 `updated_at` 내림차순이다.

```json
{"data": {"items": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `503 SEARCH_UNAVAILABLE`

```json
{"data": null, "error": {"code": "SEARCH_UNAVAILABLE", "message": "검색을 잠시 사용할 수 없습니다."}, "meta": {}}
```

### `GET /api/v1/students/{user_id}`

GitHub을 연동하지 않았으면 `github`는 `null`이다. `total_contributions`는 최근 1년 합계다. `repositories`에서 fork와 archived는 뺀다.

```json
{"data": {
  "user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f",
  "nickname": "api_kim",
  "mattermost_username": "kim_backend",
  "introduction": "API 설계를 좋아합니다.",
  "participation_status": "SEEKING",
  "campus": "DAEJEON",
  "cohort": 16,
  "class_no": 2,
  "desired_roles": ["백엔드"],
  "interest_domains": ["교육", "데이터"],
  "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}],
  "projects": [],
  "github": {"login": "example-kim", "last_synced_at": "2026-12-15T03:00:00+09:00", "total_contributions": 412, "repositories": [{"name": "books", "description": "도서 추천", "primary_language": "Python", "topics": ["django"], "html_url": "https://github.com/example/books", "pushed_at": "2026-12-10T21:00:00+09:00"}]}
}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`(없음, 탈퇴, 프로필 없음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "교육생이 없습니다."}, "meta": {}}
```

## 4. 모집글

`status`: `OPEN`(모집 중), `CLOSED`(마감)

정원이 차도 자동으로 마감하지 않는다. 작성자가 직접 마감한다.

### `GET /api/v1/recruitment-posts`

| 쿼리 | 설명 |
|---|---|
| keyword | 제목, 설명 |
| technology_ids | 쉼표로 여러 개. 하나라도 맞으면 나온다 |
| role | |
| status | 기본 `OPEN` |
| contest_id | 그 공모전의 모집글 |
| sort | `latest`(기본, 최신 글 먼저), `oldest`(오래된 글 먼저), `relevance` |
| page, size | |

```json
{"data": {"items": [{"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "headcount": 2, "accepted_count": 0, "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue"}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee"}, "contest_id": null, "contest_title": null, "created_at": "2026-12-15T14:30:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

`headcount`, `accepted_count`, `contest_title`도 색인에서 읽는다. 상세보다 최대 약 1분 늦다.

오류: `400 VALIDATION_ERROR`, `503 SEARCH_UNAVAILABLE`

```json
{"data": null, "error": {"code": "SEARCH_UNAVAILABLE", "message": "검색을 잠시 사용할 수 없습니다."}, "meta": {}}
```

### `POST /api/v1/recruitment-posts`

`contest_id`를 넣으면 공모전 기반 모집글이다.

```json
{"title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "headcount": 2, "roles": ["프론트엔드"], "technology_ids": ["2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c"], "contest_id": null}
```

응답 `201`: 상세 조회와 같은 형식.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "headcount": 2, "accepted_count": 0, "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue"}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": null, "members": [{"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front", "joined_via": "AUTHOR"}], "my_join_request": null, "my_join_proposal": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T14:30:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없는 공모전)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "공모전이 없습니다."}, "meta": {}}
```

### `GET /api/v1/recruitment-posts/{post_id}`

`accepted_count`는 작성자를 뺀 팀원 수다. `joined_via`는 `AUTHOR`, `REQUEST`, `PROPOSAL`이다.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "headcount": 2, "accepted_count": 1, "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue"}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": {"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤"}, "members": [{"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front", "joined_via": "AUTHOR"}, {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend", "joined_via": "REQUEST"}], "my_join_request": {"id": "7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e0f", "status": "ACCEPTED"}, "my_join_proposal": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T16:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "모집글이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/recruitment-posts/{post_id}`

작성자만. `headcount`는 이미 수락한 인원보다 작게 줄일 수 없다.

```json
{"title": "교육 데이터 서비스 프론트 2명", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "headcount": 3, "roles": ["프론트엔드"], "technology_ids": ["2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c"], "contest_id": null}
```

응답 `200`: 상세 조회와 같은 형식.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 2명", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "headcount": 3, "accepted_count": 1, "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue"}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": null, "members": [{"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front", "joined_via": "AUTHOR"}, {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend", "joined_via": "REQUEST"}], "my_join_request": null, "my_join_proposal": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T17:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 HEADCOUNT_BELOW_ACCEPTED`, `403 FORBIDDEN`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "HEADCOUNT_BELOW_ACCEPTED", "message": "이미 수락한 인원보다 적게 설정할 수 없습니다."}, "meta": {}}
```

### `PATCH /api/v1/recruitment-posts/{post_id}`

작성자만. 마감하거나 다시 연다. 대기 중인 요청과 제안은 바꾸지 않는다. 작성자가 직접 거절하거나 취소한다. 이미 같은 상태면 아무것도 바꾸지 않고 `200`을 준다.

```json
{"status": "CLOSED"}
```

응답 `200`

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "status": "CLOSED", "closed_at": "2026-12-15T18:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "FORBIDDEN", "message": "작성자만 마감할 수 있습니다."}, "meta": {}}
```

### `DELETE /api/v1/recruitment-posts/{post_id}`

작성자만. soft delete한다. 대기 중인 요청과 제안은 바꾸지 않는다. 삭제한 뒤에는 작성자가 그 목록을 볼 수 없고, 신청자와 제안받은 사람이 취소·거절할 수 있다.

```json
{"data": null, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "모집글이 없습니다."}, "meta": {}}
```

### `GET /api/v1/me/recruitment-posts`

`?status=OPEN&page=1&size=20`. `status`를 빼면 전부다.

```json
{"data": {"items": [{"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "headcount": 2, "accepted_count": 1, "pending_join_request_count": 2, "created_at": "2026-12-15T14:30:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"status": ["알 수 없는 값입니다."]}}, "meta": {}}
```

## 5. 참여 요청·제안

`status`: `PENDING`, `ACCEPTED`, `REJECTED`, `CANCELED`

`message`는 선택이고 500자까지다. 넘으면 `400 VALIDATION_ERROR`다.

수락 처리 순서:

1. 모집글 행을 잠근다(비관적 락).
2. 마감 여부와 남은 자리를 확인한다.
3. 상태를 바꾸고 커밋한다.
4. 커밋한 뒤 Mattermost DM을 보낸다.

DM이 실패해도 요청은 성공이다. `notification_status`가 `FAILED`가 되고 `notification_logs`에 남는다. 취소는 DM을 보내지 않고 `notification_status`가 `null`이다.

마감하거나 삭제한 글의 대기 건은 그대로 남는다. 거절·취소는 되고 수락은 안 된다(`409 POST_CLOSED`). 삭제한 글은 `post.is_deleted`가 `true`다.

### `POST /api/v1/recruitment-posts/{post_id}/join-requests`

모집 중이면 정원이 차 있어도 보낼 수 있다.

```json
{"message": "백엔드로 참여하고 싶습니다."}
```

응답 `201`

```json
{"data": {"join_request": {"id": "7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e0f", "status": "PENDING", "message": "백엔드로 참여하고 싶습니다.", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "applicant": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:00:00+09:00", "responded_at": null}, "notification_status": "SENT"}, "error": null, "meta": {}}
```

오류: `400 OWN_POST`, `404 NOT_FOUND`, `409 POST_CLOSED`, `409 DUPLICATE_REQUEST`, `409 ALREADY_MEMBER`

```json
{"data": null, "error": {"code": "DUPLICATE_REQUEST", "message": "이미 대기 중인 요청이 있습니다."}, "meta": {}}
```

### `GET /api/v1/recruitment-posts/{post_id}/join-requests`

작성자만. `?status=PENDING&page=1&size=20`

```json
{"data": {"items": [{"id": "7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e0f", "status": "PENDING", "message": "백엔드로 참여하고 싶습니다.", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "applicant": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:00:00+09:00", "responded_at": null}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "FORBIDDEN", "message": "작성자만 볼 수 있습니다."}, "meta": {}}
```

### `GET /api/v1/me/join-requests`

내가 보낸 요청. `?status=ACCEPTED&page=1&size=20`

```json
{"data": {"items": [{"id": "7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e0f", "status": "ACCEPTED", "message": "백엔드로 참여하고 싶습니다.", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "applicant": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:00:00+09:00", "responded_at": "2026-12-15T16:00:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"status": ["알 수 없는 값입니다."]}}, "meta": {}}
```

### `PATCH /api/v1/join-requests/{request_id}`

작성자는 `ACCEPTED`, `REJECTED`. 신청자는 `CANCELED`.

```json
{"status": "ACCEPTED"}
```

응답 `200`

```json
{"data": {"join_request": {"id": "7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e0f", "status": "ACCEPTED", "message": "백엔드로 참여하고 싶습니다.", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "applicant": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:00:00+09:00", "responded_at": "2026-12-15T16:00:00+09:00"}, "notification_status": "FAILED"}, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`, `409 POST_FULL`, `409 POST_CLOSED`, `409 ALREADY_RESPONDED`, `409 ALREADY_MEMBER`

```json
{"data": null, "error": {"code": "POST_FULL", "message": "모집 인원이 가득 찼습니다."}, "meta": {}}
```

### `POST /api/v1/recruitment-posts/{post_id}/join-proposals`

작성자만.

```json
{"invitee_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "message": "함께하실래요?"}
```

응답 `201`

```json
{"data": {"join_proposal": {"id": "9e0f1a2b-3c4d-4e5f-a6b7-c8d9e0f1a2b3", "status": "PENDING", "message": "함께하실래요?", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "invitee": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:10:00+09:00", "responded_at": null}, "notification_status": "SENT"}, "error": null, "meta": {}}
```

오류: `400 OWN_POST`, `403 FORBIDDEN`, `404 NOT_FOUND`, `409 POST_CLOSED`, `409 DUPLICATE_PROPOSAL`, `409 ALREADY_MEMBER`

```json
{"data": null, "error": {"code": "ALREADY_MEMBER", "message": "이미 팀원입니다."}, "meta": {}}
```

### `GET /api/v1/recruitment-posts/{post_id}/join-proposals`

작성자만. `?status=PENDING&page=1&size=20`

```json
{"data": {"items": [{"id": "9e0f1a2b-3c4d-4e5f-a6b7-c8d9e0f1a2b3", "status": "PENDING", "message": "함께하실래요?", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "invitee": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:10:00+09:00", "responded_at": null}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "FORBIDDEN", "message": "작성자만 볼 수 있습니다."}, "meta": {}}
```

### `GET /api/v1/me/join-proposals`

내가 받은 제안. `?status=PENDING&page=1&size=20`

```json
{"data": {"items": []}, "error": null, "meta": {"page": 1, "size": 20, "total": 0}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"page": ["1 이상이어야 합니다."]}}, "meta": {}}
```

### `PATCH /api/v1/join-proposals/{proposal_id}`

받은 사람은 `ACCEPTED`, `REJECTED`. 작성자는 `CANCELED`.

```json
{"status": "REJECTED"}
```

응답 `200`

```json
{"data": {"join_proposal": {"id": "9e0f1a2b-3c4d-4e5f-a6b7-c8d9e0f1a2b3", "status": "REJECTED", "message": "함께하실래요?", "post": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "is_deleted": false}, "invitee": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "mattermost_username": "kim_backend"}, "created_at": "2026-12-15T15:10:00+09:00", "responded_at": "2026-12-15T15:30:00+09:00"}, "notification_status": "SENT"}, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`, `409 POST_FULL`, `409 POST_CLOSED`, `409 ALREADY_RESPONDED`, `409 ALREADY_MEMBER`

```json
{"data": null, "error": {"code": "ALREADY_RESPONDED", "message": "이미 처리된 제안입니다."}, "meta": {}}
```

### `POST /api/v1/recruitment-posts/{post_id}/contacts`

모집글 작성자에게 Mattermost DM을 보낸다. 본문은 없다. 정해진 문구에 보낸 사람의 닉네임과 Mattermost 아이디, 글 제목을 넣는다.

- DM은 웹훅으로 나간다. 받은 사람은 문구에 적힌 아이디로 따로 메시지를 보내 답한다.
- 같은 모집글로는 한 번만 보낼 수 있다. 실패한 것은 세지 않는다.
- DM이 실패하면 요청도 실패하고 `notification_logs`에 `FAILED`로 남는다.

응답 `201`

```json
{"data": {"notification_status": "SENT"}, "error": null, "meta": {}}
```

| 코드 | 상태 | 언제 |
|---|---|---|
| OWN_POST | 400 | 내 모집글 |
| NOT_FOUND | 404 | 글이 없음, 작성자가 탈퇴 |
| POST_CLOSED | 409 | 마감된 글 |
| ALREADY_CONTACTED | 409 | 이 글로 이미 보냄 |
| MATTERMOST_UNAVAILABLE | 503 | DM 실패 |

### `POST /api/v1/students/{user_id}/contacts`

교육생에게 Mattermost DM을 보낸다. 본문과 응답은 위와 같다. 같은 교육생에게는 한 번만 보낼 수 있고, 모집글로 보낸 것은 따로 센다.

| 코드 | 상태 | 언제 |
|---|---|---|
| OWN_PROFILE | 400 | 나에게 보냄 |
| NOT_FOUND | 404 | 없음, 탈퇴, 프로필 없음 |
| NOT_SEEKING | 409 | `participation_status`가 `SEEKING`이 아님 |
| ALREADY_CONTACTED | 409 | 이미 보냄 |
| MATTERMOST_UNAVAILABLE | 503 | DM 실패 |

## 6. 공모전·행사

`kind`: `CONTEST`, `HACKATHON`, `EVENT`, `OTHER`

### `GET /api/v1/contests`

| 쿼리 | 설명 |
|---|---|
| keyword | 제목, 요약, 설명 |
| kind | |
| technology_ids | 쉼표로 여러 개 |
| dev_only | 기본 `true`. 개발 관련만 |
| open_only | `true`면 접수 마감 전만 |
| sort | `latest`(기본), `deadline` |
| page, size | |

추출하지 못한 값은 `null`이다.

```json
{"data": {"items": [{"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤", "kind": "HACKATHON", "summary": "교육 데이터를 분석하는 해커톤입니다.", "organizer": null, "apply_starts_on": "2026-12-20", "apply_ends_on": "2027-01-10", "technologies": [], "source_published_at": "2026-12-04T15:08:40+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `503 SEARCH_UNAVAILABLE`

```json
{"data": null, "error": {"code": "SEARCH_UNAVAILABLE", "message": "검색을 잠시 사용할 수 없습니다."}, "meta": {}}
```

### `GET /api/v1/contests/{contest_id}`

```json
{"data": {"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤", "source_url": "https://www.gongmoaview.com/board/insight/76", "source_category": "공모 인사이트", "source_description": "교육 데이터를 분석하는 해커톤…", "source_published_at": "2026-12-04T15:08:40+09:00", "kind": "HACKATHON", "is_dev_related": true, "summary": "교육 데이터를 분석하는 해커톤입니다.", "organizer": null, "apply_starts_on": "2026-12-20", "apply_ends_on": "2027-01-10", "eligibility": null, "technologies": []}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "공모전이 없습니다."}, "meta": {}}
```

## 7. GitHub 연동

`sync_status`: `PENDING`(수집 전), `COLLECTING`(수집 중), `SUCCEEDED`, `FAILED`. 가장 최근 `collection_runs`에서 만든다.

### `GET /api/v1/me/github`

화면은 `PENDING`이나 `COLLECTING`인 동안 주기적으로 다시 조회한다.

```json
{"data": {"login": "example-kim", "consented_at": "2026-12-15T14:00:00+09:00", "sync_status": "SUCCEEDED", "last_synced_at": "2026-12-15T14:01:00+09:00", "repository_count": 12, "total_contributions": 412, "error_message": null}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`(연동하지 않음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "연동한 GitHub 계정이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/github`

아이디를 저장하고 수집 작업 실행을 요청한다. 실행 요청이 실패해도 저장은 성공이고 `PENDING`으로 남아 다음 정기 수집이 가져간다. 없는 아이디는 수집 작업이 `FAILED`로 남긴다.

```json
{"login": "example-kim", "consent": true}
```

응답 `200`

```json
{"data": {"login": "example-kim", "consented_at": "2026-12-15T14:00:00+09:00", "sync_status": "PENDING", "last_synced_at": null, "repository_count": 0, "total_contributions": 0, "error_message": null}, "error": null, "meta": {}}
```

오류: `400 CONSENT_REQUIRED`, `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "CONSENT_REQUIRED", "message": "수집 동의가 필요합니다."}, "meta": {}}
```

### `DELETE /api/v1/me/github`

연동을 해제한다. 수집한 데이터는 화면과 추천에서 뺀다.

```json
{"data": null, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "연동한 GitHub 계정이 없습니다."}, "meta": {}}
```

## 8. AI 추천·Agent

### `POST /api/v1/recommendations`

`kind`: `TEAMMATE`(팀원 추천), `TEAM`(내게 맞는 팀), `CONTEST`(내게 맞는 공모전). 결과가 나올 때까지 기다리는 동기 요청이다. 30초를 넘기면 `503`이다.

`TEAMMATE`는 `conditions`가 필수이고 `post_id`는 선택이다. `TEAM`과 `CONTEST`는 내 프로필을 기준으로 한다.

```json
{"kind": "TEAMMATE", "post_id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "conditions": {"roles": ["백엔드"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}, "size": 5}
```

응답 `201`. 항목의 대상은 `kind`에 따라 `student`, `post`, `contest` 중 하나다.

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [{"rank": 1, "score": 0.87, "reason": "Django 저장소를 최근까지 운영했고 팀을 구하는 중입니다.", "evidence": [{"source_type": "GITHUB_REPOSITORY", "source_id": "f0e1d2c3-b4a5-4968-8776-655443322110", "excerpt": "books: 도서 추천"}], "student": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}}], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`(남의 모집글), `404 NOT_FOUND`(모집글 또는 내 프로필 없음), `503 AI_UNAVAILABLE`, `503 SEARCH_UNAVAILABLE`

```json
{"data": null, "error": {"code": "AI_UNAVAILABLE", "message": "추천을 잠시 사용할 수 없습니다."}, "meta": {}}
```

### `GET /api/v1/recommendations/{recommendation_id}`

저장한 결과를 다시 본다. 본인 것만.

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "추천 결과가 없습니다."}, "meta": {}}
```

### `GET /api/v1/agent/conversations`

`?page=1&size=20`

```json
{"data": {"items": [{"id": "d4e5f6a7-b8c9-4d0e-8f2a-3b4c5d6e7f8a", "title": "백엔드 팀원 찾기", "updated_at": "2026-12-15T16:40:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"size": ["100 이하여야 합니다."]}}, "meta": {}}
```

### `POST /api/v1/agent/conversations`

```json
{"title": "백엔드 팀원 찾기"}
```

응답 `201`

```json
{"data": {"id": "d4e5f6a7-b8c9-4d0e-8f2a-3b4c5d6e7f8a", "title": "백엔드 팀원 찾기", "updated_at": "2026-12-15T16:35:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"title": ["100자 이하여야 합니다."]}}, "meta": {}}
```

### `DELETE /api/v1/agent/conversations/{conversation_id}`

```json
{"data": null, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "대화가 없습니다."}, "meta": {}}
```

### `GET /api/v1/agent/conversations/{conversation_id}/messages`

cursor 방식. `?size=50&before=<next_cursor>`

```json
{"data": {"items": [{"id": "e5f6a7b8-c9d0-4e1f-a3b4-c5d6e7f8a9b0", "role": "ASSISTANT", "content": "Django를 쓰는 교육생 1명을 찾았습니다.", "tool_name": null, "tool_payload": null, "created_at": "2026-12-15T16:40:00+09:00"}]}, "error": null, "meta": {"next_cursor": null}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "대화가 없습니다."}, "meta": {}}
```

### `POST /api/v1/agent/conversations/{conversation_id}/messages`

```json
{"content": "Django 할 줄 아는 백엔드 팀원 찾아줘"}
```

응답 `200`, `Content-Type: text/event-stream`. 봉투를 쓰지 않는다. 화면은 `fetch`로 읽는다.

```
event: message_start
data: {"message_id": "e5f6a7b8-c9d0-4e1f-a3b4-c5d6e7f8a9b0"}

event: tool_call
data: {"tool_name": "recommend_teammates", "arguments": {"roles": ["백엔드"]}}

event: tool_result
data: {"tool_name": "recommend_teammates", "recommendation_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e"}

event: delta
data: {"text": "Django를 쓰는 교육생 "}

event: done
data: {"message_id": "e5f6a7b8-c9d0-4e1f-a3b4-c5d6e7f8a9b0"}
```

스트림 도중 실패하면 `error` 이벤트를 보내고 끝낸다.

```
event: error
data: {"code": "AI_UNAVAILABLE", "message": "응답을 만들지 못했습니다."}
```

스트림을 시작하기 전 오류: `404 NOT_FOUND`, `503 AI_UNAVAILABLE`

```json
{"data": null, "error": {"code": "AI_UNAVAILABLE", "message": "Agent를 잠시 사용할 수 없습니다."}, "meta": {}}
```

## 9. 메타버스

실시간 서버 접속 순서:

1. 화면이 `POST /api/v1/realtime/tickets`로 입장권을 받는다.
2. 화면이 실시간 서버의 `GET /channels`로 채널 목록을 받고 사용자가 채널을 고른다.
3. 화면이 고른 채널의 `room_id`에 입장권을 넣어 들어간다.
4. 실시간 서버는 Django를 부르지 않고 서명과 만료만 확인한다.

같은 맵을 정해진 수의 채널(룸)로 나눈다. 채널 수와 정원은 `src/shared/config/realtime.json`에 있다. 가득 찬 채널에는 들어갈 수 없다. 같은 사용자가 다시 접속하면 옛 접속을 끊는다.

룸 안의 상태와 메시지는 [src/shared](../src/shared/README.md#실시간-메시지)에 있다.

### `GET /channels` (실시간 서버)

Django가 아니라 실시간 서버의 HTTP다. 화면에서는 `/realtime/channels`로 부른다. 인증 없이 본다. 조회한 순간의 인원이며 자동으로 갱신하지 않는다.

`?map_key=plaza`

```json
{"data": {"items": [{"map_key": "plaza", "channel_no": 1, "room_id": "Xk3f9aQ2b", "user_count": 12, "capacity": 50}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"map_key": ["없는 맵입니다."]}}, "meta": {}}
```

### `GET /api/v1/me/character`

```json
{"data": {"avatar_key": "base", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers"}, "updated_at": "2026-12-17T13:00:00+09:00"}, "error": null, "meta": {}}
```

- `outfit`의 값은 `config/items.json`의 `item_key`에서 `/` 뒤의 이름이다. 예: `top/male_tee` → `"top": "male_tee"`.
- `null`은 안 입은 것이다. `top`과 `bottom`은 비울 수 없다. `hair_color`의 `null`은 원래 머리색이다.

오류: `404 NOT_FOUND`(아직 만들지 않음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "캐릭터가 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/character`

```json
{"avatar_key": "base", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers"}}
```

응답 `200`: `GET /api/v1/me/character`와 같은 형식.

오류: `400 UNKNOWN_AVATAR`, `400 UNKNOWN_ITEM`(없는 옷이거나 그 캐릭터가 못 입는 옷), `409 ITEM_NOT_OWNED`(값이 있는 옷인데 사지 않음)

```json
{"data": null, "error": {"code": "ITEM_NOT_OWNED", "message": "아직 사지 않은 옷이 있습니다."}, "meta": {}}
```

### `GET /api/v1/me/items`

남은 포인트와 산 상품이다. 상품 목록과 가격은 `config/items.json`을 화면이 직접 읽는다. 가격이 0인 상품은 처음부터 모두가 가진 것이라 `item_keys`에 없다.

```json
{"data": {"points": 120, "item_keys": ["top/male_hoodie"]}, "error": null, "meta": {}}
```

### `POST /api/v1/me/items`

상품을 산다. 가격은 서버가 `config/items.json`에서 읽는다.

```json
{"item_key": "top/male_hoodie"}
```

응답 `201`

```json
{"data": {"item_key": "top/male_hoodie", "points": 60}, "error": null, "meta": {}}
```

오류: `400 UNKNOWN_ITEM`, `409 ALREADY_OWNED`(가격이 0인 상품 포함), `409 NOT_ENOUGH_POINTS`

```json
{"data": null, "error": {"code": "NOT_ENOUGH_POINTS", "message": "포인트가 모자랍니다."}, "meta": {}}
```

### `POST /api/v1/me/study-sessions`

공부 모드를 시작한다. 본문은 없다. 끝나지 않은 기록이 있으면 버리고(0포인트) 새로 시작한다.

응답 `201`

```json
{"data": {"id": "0d9c8b7a-6f5e-4d3c-8b2a-1f0e9d8c7b6a", "started_at": "2026-12-17T13:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `409 STUDY_ALREADY_STARTED`(같은 순간에 두 번 시작)

```json
{"data": null, "error": {"code": "STUDY_ALREADY_STARTED", "message": "공부 모드가 이미 시작됐습니다."}, "meta": {}}
```

### `PATCH /api/v1/me/study-sessions/{session_id}`

공부 모드를 끝내고 포인트를 받는다. 시간은 서버가 시작과 끝의 차이로 잰다. 1분 미만은 버린다. 분당 포인트와 한 번에 인정하는 최대 시간은 `config/points.json`에 있다.

```json
{"status": "ENDED"}
```

응답 `200`

```json
{"data": {"id": "0d9c8b7a-6f5e-4d3c-8b2a-1f0e9d8c7b6a", "started_at": "2026-12-17T13:00:00+09:00", "ended_at": "2026-12-17T13:25:10+09:00", "minutes": 25, "earned_points": 25, "points": 145}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`, `409 STUDY_ALREADY_ENDED`(이미 끝났거나 버려진 기록)

```json
{"data": null, "error": {"code": "STUDY_ALREADY_ENDED", "message": "이미 끝난 공부 기록입니다."}, "meta": {}}
```

### `POST /api/v1/realtime/tickets`

본문 없음. 입장권은 60초 동안 유효하다.

응답 `201`

```json
{"data": {"ticket": "eyJhbGciOiJIUzI1NiJ9.example.signature", "expires_in": 60}, "error": null, "meta": {}}
```

입장권 안의 값(HS256, 비밀 키 `REALTIME_TICKET_SECRET`). 저장한 위치가 없으면 `position`은 `null`이다.

```json
{"sub": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "avatar_key": "base", "position": {"map_key": "plaza", "x": 320.0, "y": 240.0, "direction": "DOWN"}, "iat": 1797312600, "exp": 1797312660}
```

오류: `409 CHARACTER_REQUIRED`

```json
{"data": null, "error": {"code": "CHARACTER_REQUIRED", "message": "캐릭터를 먼저 만들어 주세요."}, "meta": {}}
```

### `GET /api/v1/chat-messages`

cursor 방식. `?map_key=plaza&channel_no=1&size=50&before=<next_cursor>`. `map_key`와 `channel_no`는 필수다. 그 맵의 그 채널에서 나눈 대화만 준다.

```json
{"data": {"items": [{"id": "f6a7b8c9-d0e1-4f2a-b4c5-d6e7f8a9b0c1", "sender": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim"}, "map_key": "plaza", "channel_no": 1, "content": "안녕하세요", "sent_at": "2026-12-15T17:00:00+09:00"}]}, "error": null, "meta": {"next_cursor": null}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"map_key": ["필수입니다."]}}, "meta": {}}
```

### `POST /api/v1/events/mode-switches`

```json
{"from_mode": "WEB", "to_mode": "METAVERSE"}
```

응답 `201`

```json
{"data": {"id": "0a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"to_mode": ["알 수 없는 값입니다."]}}, "meta": {}}
```

### `POST /api/v1/events/facility-interactions`

```json
{"facility_key": "recruitment_board"}
```

응답 `201`

```json
{"data": {"id": "1b2c3d4e-5f6a-4b7c-9d8e-9f0a1b2c3d4e"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"facility_key": ["없는 시설입니다."]}}, "meta": {}}
```

## 10. 통계·상태 확인

통계는 `?from=2026-12-01&to=2026-12-15`로 기간을 정한다. 날짜는 한국 시간 기준이다. 결과가 없으면 빈 목록이다.

### `GET /api/v1/stats/technologies`

`technology_id`로 한 기술만 볼 수 있다.

```json
{"data": {"items": [{"stat_date": "2026-12-14", "technology": {"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}, "demand_post_count": 4, "supply_user_count": 11}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"from": ["to보다 늦습니다."]}}, "meta": {}}
```

### `GET /api/v1/stats/recruitment`

```json
{"data": {"items": [{"stat_date": "2026-12-14", "open_post_count": 9, "created_post_count": 3, "closed_post_count": 1, "seeking_user_count": 27}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"to": ["날짜 형식이 아닙니다."]}}, "meta": {}}
```

### `GET /api/v1/stats/matching`

```json
{"data": {"items": [{"stat_date": "2026-12-14", "request_count": 7, "accepted_request_count": 2, "proposal_count": 4, "accepted_proposal_count": 1}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"from": ["필수입니다."]}}, "meta": {}}
```

### `GET /api/v1/health`

```json
{"data": {"status": "ok", "database": "ok"}, "error": null, "meta": {}}
```

오류: `503 DATABASE_UNAVAILABLE`

```json
{"data": null, "error": {"code": "DATABASE_UNAVAILABLE", "message": "DB에 연결할 수 없습니다."}, "meta": {}}
```

## 내부 API (실시간 서버 → Django)

- 실시간 서버만 부른다. 화면에는 열지 않는다.
- `X-Internal-Key` 헤더에 `INTERNAL_API_KEY` 값을 보낸다. 쿠키와 CSRF는 쓰지 않는다.
- 응답 봉투는 화면용과 같다.

| 기능 | 메서드 | 경로 | 부르는 때 |
|---|---|---|---|
| S04 | PUT | `/internal/v1/positions` | 10초마다, 퇴장할 때 |
| S07 | POST | `/internal/v1/chat-messages` | 채팅 메시지마다 |

파이프라인(Airflow)은 내부 API를 거치지 않고 PostgreSQL에 직접 쓴다.

### `PUT /internal/v1/positions`

여러 사람의 위치를 한 번에 저장한다. 퇴장할 때도 한 건짜리 목록으로 부른다. 저장된 것보다 `updated_at`이 오래된 값은 무시한다.

```json
{"positions": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "map_key": "plaza", "x": 320.0, "y": 240.0, "direction": "DOWN", "updated_at": "2026-12-15T17:00:10+09:00"}]}
```

응답 `200`. 일부만 실패해도 `200`이고 `failed`에 담는다.

```json
{"data": {"saved_count": 1, "failed": [{"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "code": "NOT_FOUND"}]}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "INTERNAL_AUTH_FAILED", "message": "내부 인증에 실패했습니다."}, "meta": {}}
```

### `POST /internal/v1/chat-messages`

실시간 서버는 저장에 성공한 뒤에 같은 채널에 전달한다. 저장에 실패하면 전달하지 않고 보낸 사람에게만 `chat_failed`를 보낸다.

```json
{"sender_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "map_key": "plaza", "channel_no": 1, "content": "안녕하세요", "sent_at": "2026-12-15T17:00:00+09:00"}
```

응답 `201`

```json
{"data": {"id": "f6a7b8c9-d0e1-4f2a-b4c5-d6e7f8a9b0c1"}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없는 사용자)

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"content": ["500자 이하여야 합니다."]}}, "meta": {}}
```

## Django가 바깥을 부르는 곳

| 대상 | 내용 | 제한 시간 | 실패하면 |
|---|---|---|---|
| Mattermost | 사용자 확인, 가입·재설정 코드 DM | 5초 | `503` |
| Mattermost | 요청·제안 알림 DM | 5초 | 요청은 성공, 실패 기록 |
| Mattermost | 작성자·교육생에게 보내는 연락 DM | 5초 | `503`, 실패 기록 |
| Airflow | `github_collection` DAG 실행, 값 `{"github_account_id": "..."}` | 5초 | 저장은 성공, 다음 정기 수집 |
| AI API | 추천, Agent | 30초 | `503` 또는 `error` 이벤트 |

Airflow 실행 요청은 `AIRFLOW_API_URL`로 두 번 부른다. 계정은 없다.

1. `GET /auth/token` → `201`, `access_token`
2. `POST /api/v2/dags/github_collection/dagRuns`, `Authorization: Bearer <access_token>`, 본문 `{"logical_date": null, "conf": {"github_account_id": "..."}}`

## 가정

결정 질문 없이 채운 항목이다. 틀리면 고친다.

1. 필드 이름은 `snake_case`다.
2. 재발급 토큰 14일, 입장권 60초, 인증 코드 5분·5회·재요청 60초, 로그인 차단 5회·5분이다.
3. 바깥 호출 제한 시간은 위 표와 같다.
4. 요청·제안·내 모집글·대화 목록은 offset, 채팅 기록과 Agent 메시지는 cursor다. `size`는 기본 20(cursor는 50), 최대 100이다.
5. 모집 중이면 정원이 차도 요청·제안은 받고 수락만 막는다.
6. 마감한 글에는 새 요청, 제안, 수락이 안 된다.
7. 마감·삭제한 글의 대기 건은 거절·취소만 된다. 탈퇴자는 `탈퇴한 사용자`로 표시한다. 비밀번호를 재설정하면 로그인 차단이 풀린다.
8. 취소는 알림을 보내지 않는다.
9. 기술 목록 추가는 관리자만 한다.
10. Agent 스트리밍은 SSE 형식이다.
11. 공모전 목록은 기본으로 개발 관련만 보여 준다.
12. 가입하면 바로 로그인한다.
13. 생성은 `201`을 쓴다. SPEC의 상태 코드에 `201`, `401`, `403`, `409`, `429`를 더했다.
14. 위치 일괄 저장은 되는 것만 저장하고, 더 오래된 위치는 버린다.
15. 채널은 맵마다 5개다. 임시값이며 `config/realtime.json`에서 바꾼다.
16. 채널 목록은 실시간 서버의 HTTP로 한 번 조회한다. 인증은 없고 인원 수만 보인다.
17. 맵은 `plaza` 하나, 캐릭터는 `base`와 `base_female` 둘, 시설은 `recruitment_board` 하나로 시작한다.
18. 벽과 시설은 타일 지도가 아니라 사각형 목록이다.
19. 상태 값은 룸 안에서 `session_id`를 키로 하는 `players`다.
20. 캐릭터의 `x`, `y`는 캐릭터의 가운데이고, 맵은 왼쪽 위가 0이다.
21. 공부 모드는 1분에 1포인트, 한 번에 최대 240분까지 인정한다. 임시값이며 `config/points.json`에서 바꾼다. 상품 가격도 임시값이다.
22. 공부 모드를 끝내는 신호를 받지 못한 기록은 다음에 시작할 때 0포인트로 버린다. 행은 남긴다.
23. AI 추천 근거의 `source_type`은 `PROFILE`, `PROFILE_PROJECT`, `GITHUB_REPOSITORY`, `GITHUB_CONTRIBUTION`, `RECRUITMENT_POST`, `CONTEST`다.

## 아직 정하지 않은 것

| 항목 | 정하는 때 |
|---|---|
| 운영 서버의 gunicorn 워커 종류와 수 | 배포 |
| 대각선 이동 허용 여부, 서버 계산 주기 | 실시간 구현 |
| 키를 뗀 신호를 놓쳤을 때의 정지 처리 | 실시간 구현 |
| 추천 개수의 상한과 기본값 | AI 구현 |
| 맵·시설의 실제 구성 | 메타버스 화면 구현 |
| 다른 사용자의 옷차림을 룸 상태에 싣는 방법 | 실시간 구현 |
| 활동 로그를 언제 어떻게 저장할지 | 실시간 처리 작업 |
| 수집·임베딩 주기 | 수집 작업 |
| 데이터가 없는 날의 집계 | 집계 작업 |
| 내부 API 호출의 제한 시간과 실패할 때 재시도 | 실시간 구현 |
