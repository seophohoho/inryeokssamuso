# API 명세

화면과 실시간 서버가 쓰는 REST API의 계약이다. 결정 이유는 [DECISIONS.md](DECISIONS.md), 테이블은 [ERD.md](ERD.md)에 있다. 요청과 응답의 형식은 [src/shared](../src/shared/README.md)의 JSON Schema가 기준이다.

## 공통 규칙

### 주소와 형식

- 화면용 API는 `/api/v1`, 내부 API는 `/internal/v1`로 시작한다.
- 화면은 Nginx를 거쳐 화면과 같은 주소로 부른다. 내부 API는 이 주소로 열지 않는다. 실행 방법은 [DEVELOPMENT.md](DEVELOPMENT.md)에 있다.
- 필드 이름은 `snake_case`다.
- ID는 UUID 문자열이다.
- 시각은 시간대를 포함한 ISO 8601(`2026-12-15T14:30:00+09:00`), 날짜는 `YYYY-MM-DD`다.
- 요청과 응답 본문은 JSON이다. Agent 메시지 응답은 스트리밍, 프로필 사진 응답은 그림 파일이다.

### 응답 봉투

모든 JSON 응답은 `data`, `error`, `meta`를 가진다.

```json
{"data": {"status": "ok"}, "error": null, "meta": {}}
```

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"title": ["이 필드는 필수 항목입니다."]}}, "meta": {}}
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

`X-Client-Mode: WEB` 또는 `METAVERSE`. 활동 로그의 `mode`에 적는다. 없거나 모르는 값이면 `WEB`이다.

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
| 수집 | 매일 03:00(한국 시간)에 모두 수집한다. 연동하면 바로 수집을 요청한다 |

- 화면의 게시판 조회는 PG에서 읽는다. ES는 에이전트(검색 도구와 추천)만 읽는다(D419). 공모전 목록도 PG에서 읽는다(D464).
- Elasticsearch가 죽어도 저장은 된다. 색인을 읽는 API만 `503 SEARCH_UNAVAILABLE`이다.
- 배치는 `updated_at`이 바뀐 행을 옮긴다. 연결 행이나 하위 항목이 바뀌면 부모 행의 `updated_at`을 갱신한다.
- `deleted_at`이 있는 행은 색인에서 지운다.
- 색인 이름은 `students`, `recruitment_posts`, `contests`다. 매핑은 별도 작업이다.

## 화면용 API 목록

| 기능 | 메서드 | 경로 | 읽는 곳 |
|---|---|---|---|
| M01 | GET | `/api/v1/auth/csrf-token` | 없음 |
| M01 | POST | `/api/v1/auth/signup-codes` | PG |
| M01 | POST | `/api/v1/auth/verification-status` | PG |
| M01 | POST | `/api/v1/auth/mattermost/slash` | PG |
| M01 | POST | `/api/v1/auth/accounts` | PG |
| M01 | POST | `/api/v1/auth/sessions` | PG |
| M01 | POST | `/api/v1/auth/tokens` | PG |
| M01 | DELETE | `/api/v1/auth/sessions/current` | PG |
| M01 | POST | `/api/v1/auth/password-reset-codes` | PG |
| M01 | POST | `/api/v1/auth/password-resets` | PG |
| M01 | GET | `/api/v1/me` | PG |
| M01 | DELETE | `/api/v1/me` | PG |
| M01 | GET | `/api/v1/me/nickname-availability` | PG |
| M02 | GET | `/api/v1/me/profile` | PG |
| M02 | PUT | `/api/v1/me/profile` | PG, GitHub |
| M03 | PATCH | `/api/v1/me/profile` | PG |
| M02 | GET | `/api/v1/profile-photos/{photo_key}` | PG, 파일 |
| M02 | PUT | `/api/v1/me/onboarding` | PG, GitHub |
| M02, S02 | POST | `/api/v1/me/onboarding/completion` | PG, GitHub |
| M02 | POST | `/api/v1/me/profile/projects` | PG |
| M02 | PUT | `/api/v1/me/profile/projects/{project_id}` | PG |
| M02 | DELETE | `/api/v1/me/profile/projects/{project_id}` | PG |
| M02 | GET | `/api/v1/technologies` | PG |
| M05, M06 | GET | `/api/v1/choices` | PG |
| M06 | GET | `/api/v1/students` | PG |
| M06 | GET | `/api/v1/students/{user_id}` | PG, 수집 |
| M05 | GET | `/api/v1/recruitment-posts` | PG |
| M04, M12 | POST | `/api/v1/recruitment-posts` | PG |
| M04 | GET | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | PUT | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | PATCH | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | DELETE | `/api/v1/recruitment-posts/{post_id}` | PG |
| M04 | GET | `/api/v1/me/recruitment-posts` | PG |
| M07 | POST | `/api/v1/recruitment-posts/{post_id}/contacts` | PG, Mattermost |
| M07 | POST | `/api/v1/students/{user_id}/contacts` | PG, Mattermost |
| M11 | GET | `/api/v1/contests` | PG |
| M11 | GET | `/api/v1/contests/{contest_id}` | PG |
| M10 | GET | `/api/v1/me/github` | PG, 수집 |
| M10 | DELETE | `/api/v1/me/github` | PG, GitHub |
| M10 | POST | `/api/v1/me/github/oauth/start` | PG |
| M10 | POST | `/api/v1/me/github/oauth/callback` | PG, GitHub |
| M10 | GET | `/api/v1/me/github/authorization` | PG |
| M13, S07, S08 | POST | `/api/v1/recommendations` | PG, ES, AI |
| M13 | GET | `/api/v1/recommendations/{recommendation_id}` | PG |
| M14 | GET | `/api/v1/agent/conversations` | PG |
| M14 | POST | `/api/v1/agent/conversations` | PG |
| M14 | DELETE | `/api/v1/agent/conversations/{conversation_id}` | PG |
| M14 | GET | `/api/v1/agent/conversations/{conversation_id}/messages` | PG |
| M14 | POST | `/api/v1/agent/conversations/{conversation_id}/messages` | PG, ES, AI |
| S02 | GET | `/api/v1/me/character` | PG |
| S02 | PUT | `/api/v1/me/character` | PG |
| S02 | DELETE | `/api/v1/me/pending-guides/{guide_key}` | PG |
| 상점 | GET | `/api/v1/me/items` | PG |
| 상점 | POST | `/api/v1/me/items` | PG |
| 카페 주문 | POST | `/api/v1/me/drink-orders` | PG |
| 가챠 | GET | `/api/v1/me/gacha` | PG |
| 가챠 | POST | `/api/v1/me/gacha/pulls` | PG |
| S01, S03 | POST | `/api/v1/realtime/tickets` | PG |
| S03 | GET | `/channels` (실시간 서버) | 실시간 서버 메모리 |
| S06 | GET | `/api/v1/chat-messages` | PG |
| - | GET | `/api/v1/stats/technologies` | 미구현 |
| - | GET | `/api/v1/stats/recruitment` | 미구현 |
| 운영 | GET | `/api/v1/health` | PG |

참여 요청, 합류 제안, 응답 관리는 없애고 연락 API로 바꿨다(D196). M10과 S11은 연락 API가 Mattermost DM을 보내는 것으로 처리한다. M08, M09, M15, M20은 수집·가공 작업이라 화면 API가 없다. 대부분의 API는 게임 화면이 부른다. 웹 화면은 인증, 공모전, GitHub 연동 확인만 부른다. `GET /api/v1/me/recruitment-posts`, `DELETE /api/v1/me`, `/api/v1/recommendations`, `/api/v1/me/drink-orders`는 API는 있지만 화면에서 부르지 않는다.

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

가입 인증용 일회용 코드와 세션 토큰을 발급한다. 서버가 먼저 DM을 보내지 않고, 사용자가 SSAFY Mattermost에서 슬래시 커맨드로 코드를 입력해 본인 계정을 확인한다. 코드는 5분 동안 유효하며, 10초 뒤에 새 코드를 발급할 수 있다. `MATTERMOST_SLASH_TOKEN`이 비어 있으면 `503 MATTERMOST_UNAVAILABLE`이다.

```json
{}
```

응답 `201`

```json
{"data": {"verification_token": "qR7vN2mK9xP4wL8cT1bY5fH0jD3sA6eU", "code": "482913", "command": "/inryeokssamuso", "expires_in": 300, "resend_after": 10}, "error": null, "meta": {}}
```

오류: `503 MATTERMOST_UNAVAILABLE`

```json
{"data": null, "error": {"code": "MATTERMOST_UNAVAILABLE", "message": "Mattermost 인증 설정이 준비되지 않았습니다."}, "meta": {}}
```

### `POST /api/v1/auth/verification-status`

발급받은 `verification_token`의 Mattermost 인증 진행 상태를 조회한다. 화면은 인증이 완료될 때까지 주기적으로 호출한다.

```json
{"verification_token": "qR7vN2mK9xP4wL8cT1bY5fH0jD3sA6eU"}
```

응답 `200`

```json
{"data": {"status": "VERIFIED", "mattermost_username": "kim_backend", "expires_in": 580}, "error": null, "meta": {}}
```

`status`는 `PENDING`, `VERIFIED`, `EXPIRED`, `CONSUMED` 중 하나다.

오류: `400 INVALID_VERIFICATION`

### `POST /api/v1/auth/mattermost/slash`

Mattermost 슬래시 커맨드 콜백이다. `application/x-www-form-urlencoded` 본문으로 `token`, `user_id`, `user_name`, `text`를 받는다. `token`이 `MATTERMOST_SLASH_TOKEN`에 쉼표로 적은 토큰 중 어느 것과도 일치하지 않으면 `403`, 설정이 비어 있으면 `503`이다.

인증이 통과하면 해당 코드의 `mattermost_user_id`, `mattermost_username`, `verified_at`을 채우고 유효 시간을 인증 시점부터 최소 10분으로 늘린다. 응답은 Mattermost 형식의 JSON(`ephemeral`)으로 내려 본인에게만 보인다.

응답 `200`

```json
{"response_type": "ephemeral", "text": "`@kim_backend` 계정의 회원가입 인증이 완료되었습니다.\n인력싸무소 화면으로 돌아가 가입을 마무리해 주세요."}
```

### `POST /api/v1/auth/accounts`

Mattermost 인증이 끝난 `verification_token`을 확인하고 계정을 만든 뒤 바로 로그인한다. 탈퇴한 교육생이 다시 가입하면 옛 계정을 되살린다.

```json
{"verification_token": "qR7vN2mK9xP4wL8cT1bY5fH0jD3sA6eU", "login_id": "apikim", "password": "correct-horse-battery", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "privacy_consent": true}
```

`privacy_consent`가 `true`가 아니면 `400 VALIDATION_ERROR`다. 동의한 시각을 사용자에 남긴다.

닉네임은 받지 않는다. 처음 닉네임은 인증된 `mattermost_username`(30자를 넘으면 앞 30자)이고, 온보딩에서 아바타를 처음 만들 때 직접 정한 이름으로 바꾼다(`POST /api/v1/me/onboarding/completion`).

`campus`, `cohort`, `class_no`는 선택이다. 빼거나 `null`을 보내면 비운다. 값은 `src/shared/config/affiliations.json`의 목록에 있어야 하고, 아니면 `400 VALIDATION_ERROR`다. 본인이 직접 입력하는 값이라 서버가 사실인지 확인하지 않는다.

`photo`는 선택이다. 규칙은 [프로필 사진](#프로필-사진)과 같다. 읽을 수 없는 사진이면 `400 VALIDATION_ERROR`이고 가입하지 않는다. 인증은 쓰지 않은 상태로 남아 다시 시도할 수 있다.

가입할 때 프로필도 같이 만든다. `participation_status`는 `SEEKING`으로 시작한다. 되살린 계정은 프로필의 세 값을 이번 입력으로 바꾼다.

응답 `201` + 인증 쿠키

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "login_id": "apikim", "nickname": "api_kim"}, "error": null, "meta": {}}
```

오류: `400 INVALID_VERIFICATION`, `400 VERIFICATION_PENDING`, `400 CODE_EXPIRED`, `409 LOGIN_ID_TAKEN`, `409 NICKNAME_TAKEN`(같은 이름을 이미 다른 사용자가 닉네임으로 씀), `409 ALREADY_REGISTERED`

```json
{"data": null, "error": {"code": "VERIFICATION_PENDING", "message": "Mattermost에서 인증 명령을 먼저 입력해 주세요."}, "meta": {}}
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

이미 폐기된 재발급 토큰이 다시 오면 그 사용자의 재발급 토큰을 모두 폐기하고 쿠키를 지운다. 재발급 요청이 겹치는 경우는 화면이 막는다. 탭 하나 안에서는 하나로 묶고(D98), 탭 사이에서는 잠금으로 한 번에 하나씩 보낸다(D446).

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

비밀번호 재설정용 일회용 코드와 세션 토큰을 발급한다. 가입 코드와 같이 Mattermost 슬래시 커맨드로 인증한다.

```json
{}
```

응답 `201`

```json
{"data": {"verification_token": "qR7vN2mK9xP4wL8cT1bY5fH0jD3sA6eU", "code": "105772", "command": "/inryeokssamuso", "expires_in": 300, "resend_after": 10}, "error": null, "meta": {}}
```

오류: `503 MATTERMOST_UNAVAILABLE`

### `POST /api/v1/auth/password-resets`

Mattermost 인증이 끝난 `verification_token`을 확인해 비밀번호를 바꾸고 그 계정의 재발급 토큰을 모두 폐기한다.

```json
{"verification_token": "qR7vN2mK9xP4wL8cT1bY5fH0jD3sA6eU", "new_password": "staple-battery-horse"}
```

응답 `200`

```json
{"data": null, "error": null, "meta": {}}
```

오류: `400 INVALID_VERIFICATION`, `400 VERIFICATION_PENDING`, `400 CODE_EXPIRED`, `400 ACCOUNT_NOT_FOUND`

```json
{"data": null, "error": {"code": "CODE_EXPIRED", "message": "인증이 만료되었습니다. 새 코드를 발급받아 주세요."}, "meta": {}}
```

### `GET /api/v1/me`

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "login_id": "apikim", "nickname": "api_kim", "mattermost_username": "kim_backend", "is_staff": false, "has_profile": true, "needs_onboarding": false, "has_character": true}, "error": null, "meta": {}}
```

`needs_onboarding`는 프로필이 있고 `onboarded_at`이 비어 있을 때 `true`다. 화면은 이 값이 `true`면 게임(`/`)에 들어올 때 게임 안 온보딩을 띄운다. `false`여도 `has_character`가 `false`면 온보딩의 아바타 생성 단계를 띄운다. 다른 화면은 막지 않는다.

오류: `401 AUTH_REQUIRED`

```json
{"data": null, "error": {"code": "AUTH_REQUIRED", "message": "로그인이 필요합니다."}, "meta": {}}
```

### `GET /api/v1/me/nickname-availability`

`nickname`(1~30자)을 다른 사용자가 쓰는지 알려 준다. 자기 닉네임은 쓸 수 있는 이름으로 본다. 대소문자가 다르면 다른 이름이다.

```
GET /api/v1/me/nickname-availability?nickname=api_kim
```

```json
{"data": {"available": true}, "error": null, "meta": {}}
```

확인한 뒤 저장하기 전에 다른 사람이 가져갈 수 있다. 저장할 때 `409 NICKNAME_TAKEN`으로 다시 막는다.

오류: `400 VALIDATION_ERROR`, `401 AUTH_REQUIRED`

### `DELETE /api/v1/me`

탈퇴한다. 계정은 soft delete하고 재발급 토큰을 모두 폐기한다. 남은 모집글은 그대로 둔다. 프로필 사진은 바로 지운다(D584).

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

### 프로필 사진

- 보낼 때는 `photo`에 그림 파일을 base64로 담는다. `data:` 머리말은 붙이지 않는다. 화면이 가운데를 256×256으로 잘라 보낸다.
- JPG, PNG, WebP만 받는다. base64 699,052자(512KB), 가로세로 1024px까지다. 넘거나 읽을 수 없으면 `400 VALIDATION_ERROR`의 `fields.photo`에 이유가 온다.
- 서버는 256×256 WebP로 새로 저장한다. 원본과 촬영 정보는 남기지 않는다.
- 받을 때는 `photo_url`이다. 사진이 없으면 `null`이다. 사진을 바꾸면 주소도 바뀐다.
- 안내원 대화와 추천이 주는 교육생에는 `photo_url`이 없다(D585).

### `GET /api/v1/profile-photos/{photo_key}`

사진 파일(`image/webp`)을 준다. 봉투가 없다. 로그인이 필요하다. 브라우저는 하루 동안 저장해 둔다.

오류: `404 NOT_FOUND`(없음, 바뀐 사진, 탈퇴)

### `GET /api/v1/me/profile`

```json
{"data": {
  "user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f",
  "photo_url": "/api/v1/profile-photos/7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "introduction": "API 설계를 좋아합니다.",
  "participation_status": "SEEKING",
  "campus": "DAEJEON",
  "cohort": 16,
  "class_no": 2,
  "desired_roles": ["백엔드"],
  "interest_domains": ["교육", "데이터"],
  "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}],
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
- `photo`는 선택이다. **빼면 지금 사진을 그대로 둔다.** `null`이면 지운다.
- `github`, `github_consent`는 선택이다. 프로필 수정 화면이 GitHub 연동을 함께 저장할 때 보낸다(D409). 프로필과 한 트랜잭션이다.
  - `github`를 보내지 않으면 연동을 건드리지 않는다(D412).
  - `"disconnect"`면 연동을 해제한다(D411). 연동이 없으면 아무 일도 없다. GitHub의 앱 승인도 취소한다.
  - `"connect"`면 `github_consent: true`가 있어야 한다. 대기 중인 GitHub 인증(§7)을 연동으로 확정하고 수집 작업 실행을 요청한다. 인증이 없거나 만료됐으면 프로필까지 아무것도 저장하지 않는다(fail-closed).

글자 수와 개수는 임시값이고 서버만 검사한다. `src/shared`의 스키마에는 없다.

```json
{"introduction": "API 설계를 좋아합니다.", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}
```

GitHub 연동을 함께 저장할 때

```json
{"introduction": "API 설계를 좋아합니다.", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"], "github": "connect", "github_consent": true}
```

응답 `200`: `GET /api/v1/me/profile`과 같은 형식.

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "photo_url": null, "introduction": "API 설계를 좋아합니다.", "participation_status": "SEEKING", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}], "projects": [], "updated_at": "2026-12-15T14:30:00+09:00"}, "error": null, "meta": {}}
```

오류

| code | 상태 | 뜻 |
|---|---|---|
| VALIDATION_ERROR | 400 | 형식 오류, 없는 기술, 동의 없이 보낸 `github: "connect"` |
| GITHUB_AUTHORIZATION_REQUIRED | 400 | 대기 중인 GitHub 인증이 없거나 만료됨 |
| GITHUB_ALREADY_LINKED | 409 | 다른 사용자가 이미 연결한 GitHub 계정 |

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"technology_ids": ["없는 기술입니다."]}}, "meta": {}}
```

### `PATCH /api/v1/me/profile`

보낸 필드만 바꾼다. 팀 참여 상태 변경에 쓴다. 필드와 제한은 `PUT`과 같다. `github`, `github_consent`는 받지 않고 보내도 무시한다. `technology_ids`를 보내면 목록을 통째로 바꾼다.

```json
{"participation_status": "IN_TEAM"}
```

`introduction`, `campus`, `cohort`, `class_no`는 `null`을 보내면 비운다. 소속이 `affiliations.json`의 목록에 없으면 `400 VALIDATION_ERROR`다.

```json
{"campus": "DAEJEON", "cohort": 17, "class_no": 4}
```

응답 `200`

```json
{"data": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "introduction": "API 설계를 좋아합니다.", "participation_status": "IN_TEAM", "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}], "projects": [], "updated_at": "2026-12-15T15:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "프로필이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/onboarding`

NPC 질문의 답만 저장한다. 게임 화면은 이 API 대신 `POST /api/v1/me/onboarding/completion`을 부른다. 모든 필드가 선택이다. 보낸 필드만 반영하고, `{}`를 보내면 건너뛰기다. 성공하면 `onboarded_at`이 채워져 `needs_onboarding`이 `false`가 된다. 이미 채워져 있으면 그대로 둔다.

```json
{"github": "connect", "github_consent": true, "campus": "DAEJEON", "cohort": 17, "class_no": 3, "desired_roles": ["백엔드"], "interest_domains": ["교육"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}
```

- `github`는 `"connect"`만 받고 `github_consent: true`가 있어야 한다. 대기 중인 GitHub 인증(§7)을 연동으로 확정하고 `github_accounts`에 동의 시각과 함께 기록한다. 인증이 없거나 만료됐으면 아무것도 저장하지 않는다(fail-closed).
- `technology_ids`를 보내면 목록을 통째로 바꾼다. 빈 배열은 모두 비운다. 보내지 않으면 그대로 둔다.
- GitHub을 연동하면 수집할 때마다 fork와 archived가 아닌 저장소의 기술이 프로필에 더해진다(D403·D404). 뺀 기술도 다음 수집 때 다시 더해진다.
- `campus`, `cohort`, `class_no`는 `affiliations.json`으로 검사한다.
- `desired_roles`, `interest_domains`는 `choices.json`의 목록에 있는 값만 각각 10개까지 받는다. 프로필 `PUT`, `PATCH`의 자유 입력은 그대로다.
- 직무, 관심 분야를 보내면 목록을 통째로 바꾼다. 보내지 않으면 그대로 둔다.
- 소속, 직무, 관심 분야, 기술, GitHub 가운데 하나라도 저장하면 프로필의 `updated_at`이 바뀐다.

응답 `200`: `GET /api/v1/me/profile`과 같은 형식.

오류

| code | 상태 | 뜻 |
|---|---|---|
| VALIDATION_ERROR | 400 | 형식 오류, 없는 기술, 목록에 없는 소속, 동의 없이 보낸 `github: "connect"` |
| GITHUB_AUTHORIZATION_REQUIRED | 400 | 대기 중인 GitHub 인증이 없거나 만료됨 |
| GITHUB_ALREADY_LINKED | 409 | 다른 사용자가 이미 연결한 GitHub 계정 |
| NOT_FOUND | 404 | 프로필 없음 |

```json
{"data": null, "error": {"code": "GITHUB_AUTHORIZATION_REQUIRED", "message": "GitHub 인증을 다시 해 주세요."}, "meta": {}}
```

### `POST /api/v1/me/onboarding/completion`

온보딩의 마지막 [아바타 생성]에서 질문의 답과 아바타를 함께 저장한다.

```json
{"answers": {"campus": "DAEJEON", "cohort": 16, "class_no": 2}, "character": {"avatar_key": "base", "skin_color": "#dea57c", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers", "laptop": "basic", "vehicle": null, "vehicle_color": null}, "nickname": "api_kim"}}
```

- `answers`는 `PUT /api/v1/me/onboarding`, `character`는 `PUT /api/v1/me/character`의 요청과 같고 규칙도 같다. 둘 다 필수이며 답이 없으면 `answers`에 `{}`를 보낸다.
- 한 트랜잭션으로 저장한다. 하나라도 실패하면 아무것도 저장하지 않는다.
- GitHub 확인은 인증 단계(§7)에서 끝난다. 이 요청은 GitHub에 묻지 않고 대기 중인 인증을 같은 트랜잭션에서 확정한다.

응답 `200`: `GET /api/v1/me/character`와 같은 형식.

오류: 위 두 API의 오류와 같다. `VALIDATION_ERROR`의 `fields` 이름은 `answers.campus`처럼 앞에 `answers.`나 `character.`가 붙는다.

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

현재 구현은 `keyword`와 페이지를 받지 않는다. 이름순 전체 목록을 `data` 배열로 준다. 아래 형식과 다르다. 이름과 별칭 검색은 화면이 받은 목록에서 한다(D517).

`aliases`는 기술의 다른 이름이다. 기술이 담기는 모든 응답에 있고, 별칭이 없으면 빈 배열이다(D518).

```json
{"data": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}], "error": null, "meta": {}}
```

계약 형식:

```json
{"data": {"items": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"size": ["100 이하여야 합니다."]}}, "meta": {}}
```

### `GET /api/v1/choices`

게시판의 직무·관심 분야 선택지다. 저장된 값을 PostgreSQL에서 바로 센다. 글이나 프로필을 저장하면 바로 생긴다.

| 필드 | 모으는 곳 |
|---|---|
| `post_roles` | 모집글의 직무. 마감한 글도 센다. 지운 글은 세지 않는다 |
| `student_roles` | 교육생의 희망 직무. 탈퇴한 교육생은 세지 않는다 |
| `interest_domains` | 교육생의 관심 분야. 탈퇴한 교육생은 세지 않는다 |

필드마다 많이 쓰인 순서로 최대 100개다. 쓰인 수가 같으면 글자 코드순이다(영문이 한글보다 앞).

```json
{"data": {"post_roles": ["프론트엔드", "백엔드"], "student_roles": ["백엔드"], "interest_domains": ["교육", "데이터"]}, "error": null, "meta": {}}
```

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
| sort | `latest`, `relevance`. 어느 값이든 `latest`로 정렬한다 |
| page, size | |

- PostgreSQL에서 바로 읽는다. 가입, 프로필 저장, 팀 참여 상태 변경이 저장 직후 보인다.
- 검색하는 본인은 결과에서 뺀다.
- `technology_ids`는 하나라도 맞으면 나온다.
- `keyword`는 띄어쓰기로 낱말을 나누고, 낱말이 대소문자 구분 없이 글자 그대로 들어 있는지 본다. 형태소 분석은 없다.
- `keyword`는 낱말이 모두 있어야 나온다. 낱말이 닉네임, 소개, 프로젝트(제목, 설명)에 나뉘어 있어도 된다.
- `latest`는 `updated_at` 내림차순이다.
- `campus`, `cohort`, `class_no`는 적지 않은 교육생이면 `null`이다.

```json
{"data": {"items": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "photo_url": "/api/v1/profile-photos/7c9e6679-7425-40de-944b-e07fc1f90ae7", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

### `GET /api/v1/students/{user_id}`

GitHub을 연동하지 않았으면 `github`는 `null`이다. `total_contributions`는 최근 1년 합계다. `contributions`는 최근 1년 중 기여가 있는 날만 날짜 오름차순으로 담는다. 수집 전이면 빈 배열이다. `repositories`에서 fork와 archived는 뺀다.

```json
{"data": {
  "user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f",
  "nickname": "api_kim",
  "photo_url": "/api/v1/profile-photos/7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "mattermost_username": "kim_backend",
  "introduction": "API 설계를 좋아합니다.",
  "participation_status": "SEEKING",
  "campus": "DAEJEON",
  "cohort": 16,
  "class_no": 2,
  "desired_roles": ["백엔드"],
  "interest_domains": ["교육", "데이터"],
  "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}],
  "projects": [],
  "github": {"login": "example-kim", "last_synced_at": "2026-12-15T03:00:00+09:00", "total_contributions": 412, "contributions": [{"date": "2026-12-10", "count": 3}], "repositories": [{"name": "books", "description": "도서 추천", "primary_language": "Python", "topics": ["django"], "html_url": "https://github.com/example/books", "pushed_at": "2026-12-10T21:00:00+09:00"}]}
}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`(없음, 탈퇴, 프로필 없음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "교육생이 없습니다."}, "meta": {}}
```

## 4. 모집글

`status`: `OPEN`(모집 중), `CLOSED`(마감)

자동으로 마감하지 않는다. 작성자가 직접 마감한다.

### `GET /api/v1/recruitment-posts`

| 쿼리 | 설명 |
|---|---|
| keyword | 제목, 설명 |
| technology_ids | 쉼표로 여러 개. 하나라도 맞으면 나온다 |
| role | |
| status | 기본 `OPEN` |
| contest_id | 그 공모전의 모집글 |
| sort | `latest`(기본, 최신 글 먼저), `oldest`(오래된 글 먼저), `relevance`(`latest`로 정렬한다) |
| page, size | |

- PostgreSQL에서 바로 읽는다. 글을 쓰고, 고치고, 마감하고, 지우면 저장 직후 보인다.
- `keyword`는 띄어쓰기로 낱말을 나누고, 낱말이 대소문자 구분 없이 글자 그대로 들어 있는지 본다. 형태소 분석은 없다.
- `keyword`는 낱말이 하나라도 제목이나 설명에 있으면 나온다.
- `latest`는 `created_at` 내림차순, `oldest`는 오름차순이다.

```json
{"data": {"items": [{"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "kind": "PROJECT", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue", "aliases": ["Vue.js", "Vue3", "뷰"]}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee"}, "contest_id": null, "contest_title": null, "contest_url": null, "external_url": null, "created_at": "2026-12-15T14:30:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

`kind`는 `CONTEST`(공모전), `HACKATHON`(해커톤), `PROJECT`(프로젝트), `OTHER`(기타)다. `contest_url`은 그 대회의 원문 주소이고 대회가 없으면 `null`이다. `external_url`은 작성자가 직접 적은 대회 주소이고 없으면 `null`이다. 둘이 함께 오는 글은 없다. `contest_title`과 `contest_url`은 대회에서 바로 읽는다. 대회 제목이 바뀌면 목록도 바로 바뀐다. 탈퇴한 작성자의 `nickname`은 `탈퇴한 사용자`다.

오류: `400 VALIDATION_ERROR`

### `POST /api/v1/recruitment-posts`

`kind`는 꼭 넣는다. `CONTEST`와 `HACKATHON`은 `contest_id`(수집된 대회)나 `external_url`(직접 적은 주소) 가운데 하나만 있어야 하고, `PROJECT`와 `OTHER`는 둘 다 `null`이어야 한다. `external_url`은 `http://`나 `https://`로 시작하고 500자까지다. 빼거나 빈 문자열이면 `null`로 본다. 수집된 대회와 같은 주소여도 그대로 저장하고 대회와 잇지 않는다. 어기면 `400 VALIDATION_ERROR`이고 `fields`의 `contest_id`나 `external_url`에 이유가 온다.

```json
{"kind": "PROJECT", "title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "roles": ["프론트엔드"], "technology_ids": ["2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c"], "contest_id": null, "external_url": null}
```

응답 `201`: 상세 조회와 같은 형식.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "kind": "PROJECT", "title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue", "aliases": ["Vue.js", "Vue3", "뷰"]}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": null, "external_url": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T14:30:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없는 공모전), `409 CONTEST_CLOSED`(접수가 마감된 공모전)

```json
{"data": null, "error": {"code": "CONTEST_CLOSED", "message": "접수가 마감된 공모전으로는 모집글을 쓸 수 없습니다."}, "meta": {}}
```

`apply_ends_on`이 오늘(한국 시각)보다 앞이면 마감이다. 마감일 당일까지는 쓸 수 있다. `apply_ends_on`이 `null`이면 마감으로 보지 않는다. `external_url`로 적은 대회는 마감일을 알 수 없어 검사하지 않는다.

### `GET /api/v1/recruitment-posts/{post_id}`

`contest`는 수집된 대회를 골랐으면 `{"id", "source_title", "source_url", "apply_ends_on"}`이다. `apply_ends_on`은 접수 마감일이고 모르면 `null`이다. `external_url`은 작성자가 직접 적은 대회 주소다. 서비스가 확인한 주소가 아니다.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "kind": "HACKATHON", "title": "교육 데이터 서비스 프론트 구합니다", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue", "aliases": ["Vue.js", "Vue3", "뷰"]}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": {"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤", "source_url": "https://example.com/contests/edu-data-hackathon", "apply_ends_on": "2027-01-10"}, "external_url": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T16:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "모집글이 없습니다."}, "meta": {}}
```

### `PUT /api/v1/recruitment-posts/{post_id}`

작성자만. `kind`와 `contest_id`의 규칙은 작성과 같다. 글에 이어진 공모전이 마감됐으면 다른 공모전으로 바꾸는 것까지 포함해 아무것도 고칠 수 없다.

```json
{"kind": "PROJECT", "title": "교육 데이터 서비스 프론트 2명", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "roles": ["프론트엔드"], "technology_ids": ["2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c"], "contest_id": null, "external_url": null}
```

응답 `200`: 상세 조회와 같은 형식.

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "kind": "PROJECT", "title": "교육 데이터 서비스 프론트 2명", "description": "학습 기록을 분석하는 서비스를 만듭니다.", "status": "OPEN", "roles": ["프론트엔드"], "technologies": [{"id": "2e0f9a8b-7c6d-4e5f-8b2c-3d4e5f6a7b8c", "name": "Vue", "aliases": ["Vue.js", "Vue3", "뷰"]}], "author": {"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "nickname": "vue_lee", "mattermost_username": "lee_front"}, "contest": null, "external_url": null, "closed_at": null, "created_at": "2026-12-15T14:30:00+09:00", "updated_at": "2026-12-15T17:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`, `403 FORBIDDEN`, `404 NOT_FOUND`, `409 CONTEST_CLOSED`(이어진 공모전이나 새로 고른 공모전이 마감됨)

```json
{"data": null, "error": {"code": "FORBIDDEN", "message": "작성자만 수정할 수 있습니다."}, "meta": {}}
```

### `PATCH /api/v1/recruitment-posts/{post_id}`

작성자만. 마감하거나 다시 연다. 이미 같은 상태면 아무것도 바꾸지 않고 `200`을 준다. 글에 이어진 공모전이 마감됐으면 마감은 되지만 다시 열 수 없다.

```json
{"status": "CLOSED"}
```

응답 `200`

```json
{"data": {"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "status": "CLOSED", "closed_at": "2026-12-15T18:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `403 FORBIDDEN`, `404 NOT_FOUND`, `409 CONTEST_CLOSED`(이어진 공모전이 마감된 글을 다시 열 때)

```json
{"data": null, "error": {"code": "FORBIDDEN", "message": "작성자만 마감할 수 있습니다."}, "meta": {}}
```

### `DELETE /api/v1/recruitment-posts/{post_id}`

작성자만. soft delete한다.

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
{"data": {"items": [{"id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "title": "교육 데이터 서비스 프론트 구합니다", "status": "OPEN", "created_at": "2026-12-15T14:30:00+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"status": ["알 수 없는 값입니다."]}}, "meta": {}}
```

## 5. 연락

### `POST /api/v1/recruitment-posts/{post_id}/contacts`

모집글 작성자에게 Mattermost DM을 보낸다. 본문은 없다. 정해진 문구에 보낸 사람의 닉네임과 Mattermost 아이디, 글 제목을 넣는다.

- DM은 웹훅으로 나간다. 받은 사람은 문구에 적힌 아이디로 따로 메시지를 보내 답한다.
- 같은 모집글로는 한 번만 보낼 수 있다. 실패한 것은 세지 않는다.
- DM이 실패하면 요청도 실패하고 `notification_logs`에 `FAILED`로 남는다.
- 상대에게 보낸 뒤 보낸 사람에게도 확인 DM을 보낸다. 결과는 `receipt_status`(`SENT`, `FAILED`)에 담는다. 확인 DM만 실패하면 요청은 성공이고 화면이 따로 알린다. 다시 보내지 않는다.
- 두 통을 차례로 보내므로 최대 10초쯤 걸린다.

응답 `201`

```json
{"data": {"notification_status": "SENT", "receipt_status": "SENT"}, "error": null, "meta": {}}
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
| eligibility | 참가 대상 하나. `누구나`, `일반인`, `대학생`, `대학원생`, `고등학생`, `중학생`, `청소년`, `기타` |
| field | 분야 하나. `웹`, `모바일`, `AI/데이터`, `게임`, `기타` |
| region | 지역 하나. `전국` 또는 시·도 짧은 이름(`서울`, `경기`, `충북`…) |
| dev_only | 기본 `true`. 개발 관련만 |
| open_only | `true`면 접수 마감 전만 |
| sort | `latest`(기본), `deadline` |
| page, size | |

추출하지 못한 값은 `null`이다.

```json
{"data": {"items": [{"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤", "kind": "HACKATHON", "summary": "교육 데이터를 분석하는 해커톤입니다.", "organizer": null, "apply_starts_on": "2026-12-20", "apply_ends_on": "2027-01-10", "technologies": [], "eligibility": ["대학생"], "field": ["AI/데이터"], "region": "전국", "source_published_at": "2026-12-04T15:08:40+09:00"}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

오류: `503 SEARCH_UNAVAILABLE`

```json
{"data": null, "error": {"code": "SEARCH_UNAVAILABLE", "message": "검색을 잠시 사용할 수 없습니다."}, "meta": {}}
```

### `GET /api/v1/contests/{contest_id}`

```json
{"data": {"id": "5b6c7d8e-9f0a-4b1c-a2d3-e4f5a6b7c8d9", "source_title": "교육 데이터 해커톤", "source_url": "https://www.gongmoaview.com/board/insight/76", "source_category": "공모 인사이트", "source_description": "교육 데이터를 분석하는 해커톤…", "source_published_at": "2026-12-04T15:08:40+09:00", "kind": "HACKATHON", "is_dev_related": true, "summary": "교육 데이터를 분석하는 해커톤입니다.", "organizer": null, "apply_starts_on": "2026-12-20", "apply_ends_on": "2027-01-10", "eligibility": [], "field_raw": null, "field": ["기타"], "region_raw": null, "region": null, "activity_period": null, "prize": null, "technologies": []}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "공모전이 없습니다."}, "meta": {}}
```

## 7. GitHub 연동

GitHub OAuth로 본인이 인증한 계정만 연동한다. 아이디를 직접 적는 길은 없다.

1. 화면이 팝업을 열고 `POST /me/github/oauth/start`가 준 주소로 보낸다.
2. 사용자가 승인하면 GitHub가 화면의 `/github/connected`로 `code`, `state`를 붙여 돌려보낸다.
3. 그 화면이 두 값을 `POST /me/github/oauth/callback`에 보낸다. 서버가 계정을 확인해 30분짜리 대기 인증으로 둔다.
4. `PUT /me/profile`, `PUT /me/onboarding`, `POST /me/onboarding/completion`의 `github: "connect"`가 연동으로 확정한다.

`sync_status`: `PENDING`(수집 전), `COLLECTING`(수집 중), `SUCCEEDED`, `FAILED`. 가장 최근 `collection_runs`에서 만든다.

### `GET /api/v1/me/github`

화면은 `PENDING`이나 `COLLECTING`인 동안 3초마다 다시 조회하고 1분 뒤 멈춘다(D406). 응답 형식은 `profile.json`의 `github_link`다.

```json
{"data": {"login": "example-kim", "consented_at": "2026-12-15T14:00:00+09:00", "sync_status": "SUCCEEDED", "last_synced_at": "2026-12-15T14:01:00+09:00", "repository_count": 12, "total_contributions": 412, "error_message": null}, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`(연동하지 않음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "연동한 GitHub 계정이 없습니다."}, "meta": {}}
```

### `POST /api/v1/me/github/oauth/start`

보내는 값은 없다. 만료된 대기 인증을 지운다. 권한(scope)은 요청하지 않는다.

```json
{"data": {"authorize_url": "https://github.com/login/oauth/authorize?client_id=Iv1.example&redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fgithub%2Fconnected&state=signed-value&prompt=select_account"}, "error": null, "meta": {}}
```

오류: `503 GITHUB_UNAVAILABLE`(OAuth 설정이 없음)

### `POST /api/v1/me/github/oauth/callback`

```json
{"code": "9f8e7d6c5b4a", "state": "signed-value"}
```

응답 `200`

```json
{"data": {"login": "example-kim", "expires_at": "2026-12-20T14:30:00+09:00"}, "error": null, "meta": {}}
```

| code | 상태 | 뜻 |
|---|---|---|
| VALIDATION_ERROR | 400 | 형식 오류 |
| GITHUB_AUTHORIZATION_REQUIRED | 400 | `state`가 틀렸거나 다른 사용자의 것이거나 10분이 지남, GitHub가 `code`를 거절함 |
| GITHUB_ALREADY_LINKED | 409 | 다른 사용자가 이미 연결한 GitHub 계정 |
| GITHUB_UNAVAILABLE | 503 | GitHub 장애, 시간 초과, OAuth 설정이 없음 |

### `GET /api/v1/me/github/authorization`

대기 중인 인증을 준다. 응답은 위와 같다. 없거나 만료됐으면 `404 NOT_FOUND`다.

### `DELETE /api/v1/me/github`

연동을 해제한다. 수집한 데이터는 화면과 추천에서 뺀다. 저장한 토큰과 대기 인증을 지우고 GitHub의 앱 승인을 취소한다. 취소가 실패해도 해제는 성공이다.

```json
{"data": null, "error": null, "meta": {}}
```

오류: `404 NOT_FOUND`

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "연동한 GitHub 계정이 없습니다."}, "meta": {}}
```

## 8. AI 추천·Agent

### `POST /api/v1/recommendations`

`kind`: `TEAMMATE`(팀원 추천), `TEAM`(내게 맞는 팀), `CONTEST`(내게 맞는 공모전). 결과가 나올 때까지 기다리는 동기 요청이다. 25초 안에 후보를 찾지 못하면 `503`이고, 추천 이유만 늦으면 기본 문장을 넣어 응답한다.

`TEAMMATE`는 `conditions`가 필수이고 `post_id`와 `include_similar`는 선택이다. `TEAM`과 `CONTEST`는 내 프로필을 기준으로 한다.

`TEAMMATE`는 먼저 조건에 정확히 맞는 사람만 찾는다. `roles` 중 하나를 희망 역할로 갖고 `technology_ids`를 모두 보유한 사람이다. `post_id`만 주면 모집글의 역할과 기술이 조건이 된다. 정확히 맞는 사람이 `size`보다 적으면 있는 만큼만 돌려주고 빈 목록일 수도 있다. `include_similar`가 `true`이면 모자란 자리를 조건과 완전히 같지는 않지만 비슷한 사람으로 채운다. 항목의 `match_type`은 `EXACT`(조건 일치) 또는 `SIMILAR`(유사)이고, `EXACT`가 항상 앞선다. 조건에 역할도 기술도 없으면 모두 `SIMILAR`다.

```json
{"kind": "TEAMMATE", "post_id": "c4b7e1a2-9d3f-4a6b-b8c5-2e1f0a9d8c7b", "conditions": {"roles": ["백엔드"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}, "include_similar": false, "size": 5}
```

응답 `201`. 항목의 대상은 `kind`에 따라 `student`, `post`, `contest` 중 하나다.

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [{"rank": 1, "match_type": "EXACT", "score": 0.87, "reason": "Django 저장소를 최근까지 운영했고 팀을 구하는 중입니다.", "evidence": [{"source_type": "GITHUB_REPOSITORY", "source_id": "f0e1d2c3-b4a5-4968-8776-655443322110", "excerpt": "books: 도서 추천"}], "student": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}]}}], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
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
data: {"tool_name": "recommend_teammates", "recommendation_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "roster": [{"user_id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d", "nickname": "김싸피", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 3, "desired_roles": ["백엔드"], "interest_domains": ["AI"], "technologies": [{"id": "c3d4e5f6-a7b8-4c9d-8e0f-1a2b3c4d5e6f", "name": "Django", "aliases": []}]}]}

event: delta
data: {"text": "Django를 쓰는 교육생 "}

event: done
data: {"message_id": "e5f6a7b8-c9d0-4e1f-a3b4-c5d6e7f8a9b0"}
```

Agent는 대화 기록 최근 20개를 모델에 보내고, 모델이 부른 도구를 서버가 실행한 뒤 결과를 다시 모델에 준다. 도구 호출은 한 답변에 최대 3번이다.

| 도구 | 하는 일 |
|---|---|
| `recommend_teammates` | `roles`, `technology_names`, `include_similar`, `size`로 팀원 추천. 결과가 `recommendation_id`로 저장된다 |
| `search_contests` | 키워드, 종류, 접수 중 여부, 정렬로 공모전 검색 |
| `search_students` | 키워드, 기술, 희망 직무, 참여 상태, 캠퍼스, 기수, 반으로 교육생 조회 |

- `tool_result`에는 `recommendation_id`가 팀원 추천일 때만 들어 있다. 카드는 `GET /api/v1/recommendations/{id}`로 불러온다.
- `tool_result`의 `roster`는 팀원 추천과 교육생 조회가 찾은 교육생 전원의 요약이다. 한 명도 없으면 넣지 않는다. 화면은 이 명단으로 서류 연출을 만든다.
- `tool_result`의 `students`는 닉네임으로 지목한 교육생만 담는다. 대화 창의 프로필 카드에 쓴다.
- 공모전 검색 결과는 스트림에 싣지 않는다. `done` 뒤에 메시지 목록을 다시 불러오면 `role`이 `TOOL`인 메시지의 `tool_payload`에 `arguments`와 `contests` 또는 `students`가 들어 있다.
- `delta`는 완성된 답변을 6글자씩 나눠 보낸다. 모델 응답 자체는 한 번에 받는다.
- 기술 이름은 서버가 기술 목록의 ID로 바꾼다. 목록에 없는 이름은 조건에서 빼고 모델에게 알려 안내하게 한다.
- 답변을 만들지 못하면 `ASSISTANT` 메시지로 실패 안내 문장을 저장해 대화 기록의 순서를 지킨다.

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
4. 실시간 서버는 들어올 때 Django를 부르지 않고 서명과 만료만 확인한다. 입장권이 틀리면 `4102`로 거절한다.

채널 하나가 룸 하나이고, 룸 하나에 모든 맵이 들어 있다. 채널 수(5)와 정원(50)은 `src/shared/config/realtime.json`에 있다. 가득 찬 채널에는 들어갈 수 없다. 같은 사용자가 다시 접속하면 옛 접속을 `4101`로 끊는다.

네트워크가 끊기면 실시간 서버가 `reconnect_window_ms`(10초) 동안 자리를 잡아 둔다. 화면은 재접속 토큰으로 이어 붙이며 입장권을 다시 받지 않는다. 탭 닫기와 새로고침은 바로 내보낸다.

룸 안의 상태와 메시지는 [src/shared](../src/shared/README.md#실시간-메시지)에 있다.

### `GET /channels` (실시간 서버)

Django가 아니라 실시간 서버의 HTTP다. 화면에서는 `/realtime/channels`로 부른다. 인증 없이 본다. 조회한 순간의 인원이며 자동으로 갱신하지 않는다. 인원은 채널 전체 인원이고 맵별 인원은 주지 않는다.

```json
{"data": {"items": [{"channel_no": 1, "room_id": "Xk3f9aQ2b", "user_count": 12, "capacity": 50}]}, "error": null, "meta": {}}
```

### `GET /api/v1/me/character`

```json
{"data": {"avatar_key": "base", "skin_color": "#dea57c", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers", "laptop": "basic", "vehicle": null, "vehicle_color": null}, "pending_guides": ["BOARD", "STUDY"], "updated_at": "2026-12-17T13:00:00+09:00"}, "error": null, "meta": {}}
```

- `outfit`의 값은 `config/items.json`의 `item_key`에서 `/` 뒤의 이름이다. 예: `top/male_tee` → `"top": "male_tee"`.
- `null`은 안 입은 것이다. `top`과 `bottom`은 비울 수 없다. `hair_color`의 `null`은 원래 머리색이다.
- `laptop`은 앉았을 때 책상에 놓이는 노트북이다. 응답에는 항상 들어 있다. 저장한 적이 없으면 기본 노트북(`basic`)이다.
- `vehicle`은 타고 있는 탈것이다. 응답에는 항상 들어 있다. `null`은 타지 않은 것이다.
- `vehicle_color`는 탈것에 칠한 색이다(`#rrggbb`, 소문자). 응답에는 항상 들어 있다. `null`은 원래 색이다. 탈것을 바꾸거나 내려도 그대로 남는다.
- `skin_color`는 피부색이다. `#`과 소문자 16진수 여섯 자리(`#rrggbb`)다. 비울 수 없다. 몸 그림에 그려진 색은 `#dea57c`다.
- `pending_guides`는 아직 닫지 않은 튜토리얼이다. `MOVE`(움직이기), `BOARD`(게시판), `STUDY`(공부 모드) 중 남은 것만 들어 있다. 캐릭터를 처음 만들 때 셋이 모두 들어간다. 튜토리얼이 생기기 전에 만든 캐릭터는 빈 목록이다.

오류: `404 NOT_FOUND`(아직 만들지 않음)

```json
{"data": null, "error": {"code": "NOT_FOUND", "message": "캐릭터가 없습니다."}, "meta": {}}
```

### `PUT /api/v1/me/character`

```json
{"avatar_key": "base", "skin_color": "#dea57c", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers", "laptop": "basic", "vehicle": null, "vehicle_color": null}, "nickname": "api_kim"}
```

- `skin_color`는 필수다. 없거나 `null`이거나 형식이 다르면 `400 VALIDATION_ERROR`다. 서버는 형식만 보고 어떤 색인지는 가리지 않는다.
- `outfit.laptop`은 빼도 된다. 빼면 기본 노트북(`basic`)으로 저장한다. `null`은 보낼 수 없다. 노트북도 옷과 같이 가진 것만 쓸 수 있다. 기본 노트북은 시작 아이템이라 캐릭터를 처음 만들 때 받는다.
- `outfit.vehicle`은 빼도 된다. 빼거나 `null`을 보내면 탈것에서 내린다. 탈것도 가진 것만 탈 수 있다. 시작 아이템인 탈것은 없다. 저장하면 탄 상태가 되고, 타고 내리는 API는 따로 없다. 탄 동안의 속도는 `config/realtime.json`의 `ride_speeds_px_per_s`에 탈것마다 있고, 충돌 크기는 `ride_half_px`다. `ride_slim_vehicles`에 든 좁은 탈것(전동 킥보드, 장난감 말, 자전거, 스쿠터, 낙타, 말, 오토바이, 슈퍼바이크, 유니콘, 페가수스)은 충돌 크기만 걷는 사람과 같다.
- `outfit.vehicle_color`는 빼도 된다. 빼거나 `null`을 보내면 원래 색이 된다. 형식이 틀리면 `400 VALIDATION_ERROR`다. 색은 상품이 아니어서 가진 것인지 검사하지 않는다.
- `avatar_key`는 캐릭터를 처음 만들 때만 고른다. 캐릭터가 있으면 저장된 값과 같은 값을 보내야 한다.
- `nickname`(1~30자)은 캐릭터를 처음 만들 때 필수다. 캐릭터와 한 트랜잭션으로 저장한다.
- 캐릭터가 있으면 `nickname`을 보낼 수 없다.
- 캐릭터를 처음 만들 때 머리, 윗옷, 아래옷은 그 캐릭터가 입을 수 있는 것 중 무엇이든 고른다. 다른 부위는 `config/items.json`에서 `starter`가 `true`인 것만 입을 수 있다. 입은 옷과 시작 포인트(`config/points.json`의 `starter_points`)를 캐릭터와 한 트랜잭션으로 지급한다. 고르지 않은 옷은 상점에서 사야 한다.
- 닉네임이 바뀌면 프로필과 내 모집글의 `updated_at`이 바뀐다. 검색에 새 이름을 반영하기 위해서다.

응답 `200`: `GET /api/v1/me/character`와 같은 형식.

오류: `400 UNKNOWN_AVATAR`, `400 UNKNOWN_ITEM`(없는 옷·노트북·탈것이거나 그 캐릭터가 못 입는 옷), `409 ITEM_NOT_OWNED`(가지고 있지 않은 옷·노트북·탈것. 처음 만들 때는 시작 아이템이 아닌 것), `400 NICKNAME_REQUIRED`(처음 만드는데 닉네임이 없음), `409 NICKNAME_TAKEN`(다른 사용자가 씀), `409 NICKNAME_LOCKED`(이미 캐릭터가 있는데 닉네임을 보냄), `409 AVATAR_LOCKED`(이미 캐릭터가 있는데 다른 `avatar_key`를 보냄)

```json
{"data": null, "error": {"code": "ITEM_NOT_OWNED", "message": "가지고 있지 않은 옷이 있습니다."}, "meta": {}}
```

### `DELETE /api/v1/me/pending-guides/{guide_key}`

사용자가 튜토리얼을 닫으면 남은 목록에서 뺀다. 이미 빠진 것을 다시 보내도 `200`이다.

응답 `200`: `data`는 `null`이다.

오류: `400 UNKNOWN_GUIDE`(없는 이름), `404 NOT_FOUND`(캐릭터가 없음)

### `GET /api/v1/me/items`

남은 포인트와 가진 상품이다. 상품 목록과 가격은 `config/items.json`을 화면이 직접 읽는다. 아바타를 처음 만들 때 지급한 옷과 기본 노트북도 `item_keys`에 들어간다.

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

오류: `400 UNKNOWN_ITEM`, `409 ALREADY_OWNED`(아바타를 만들 때 받은 옷 포함), `409 NOT_ENOUGH_POINTS`

```json
{"data": null, "error": {"code": "NOT_ENOUGH_POINTS", "message": "포인트가 모자랍니다."}, "meta": {}}
```

### `POST /api/v1/me/drink-orders`

카페에서 음료를 주문한다. 가격은 서버가 `config/drinks.json`에서 읽어 포인트에서 뺀다. 같은 음료를 여러 번 주문할 수 있다. 주문은 가진 상품(`item_keys`)에 들어가지 않는다.

```json
{"drink_key": "americano"}
```

응답 `201`. `points`는 주문한 뒤 남은 포인트다.

```json
{"data": {"id": "5b1e7c2a-9d3f-4a6b-8c0e-2f4a6b8c0d1e", "drink_key": "americano", "price": 5, "points": 55}, "error": null, "meta": {}}
```

오류: `400 UNKNOWN_DRINK`, `409 NOT_ENOUGH_POINTS`

서버는 같은 주문이 두 번 온 것을 가려내지 않는다. 요청마다 주문 하나를 만든다. 화면은 아직 이 API를 부르지 않는다. 주문 화면은 기획이 정해진 뒤에 붙인다.

### `GET /api/v1/me/gacha`

남은 티켓 수(`tickets`)와, 다음 한 장이 꽝일 확률(%)이다. `duplicate_percent`는 등급별 확률과 이미 가진 상품으로 서버가 계산하고 소수 첫째 자리까지 답한다. 캐릭터가 없으면 `null`이다. 등급별 확률과 뽑는 값은 `config/gacha.json`을, 상품의 등급은 `config/items.json`을 화면이 직접 읽는다.

```json
{"data": {"tickets": 201, "duplicate_percent": 12.5}, "error": null, "meta": {}}
```

### `POST /api/v1/me/gacha/pulls`

상품을 뽑는다. 결과는 서버가 정한다. 등급을 먼저 뽑고, 그 등급에서 내 캐릭터가 쓸 수 있는 상품 하나를 같은 확률로 고른다. 티켓은 한 장에 1장이고, 포인트 값은 서버가 `config/gacha.json`의 `draw_price`에서 읽는다.

```json
{"id": "5b1e7c2a-9d3f-4a6b-8c0e-2f4a6b8c0d1e", "draw_count": 1, "paid_with": "TICKET"}
```

- `id`: 화면이 누를 때마다 만드는 UUID
- `draw_count`: `1` 또는 `10`
- `paid_with`: `TICKET` 또는 `POINT`. 티켓이 모자라도 포인트로 채우지 않는다

응답 `201`. `draws`는 뽑은 순서다. `is_duplicate`가 `true`면 이미 가진 상품이라 꽝이다. 아니면 상품이 `GET /api/v1/me/items`의 `item_keys`에 들어간다. `points`는 남은 포인트, `tickets`는 남은 티켓 수고, `duplicate_percent`는 이번에 얻은 상품까지 넣어 다시 계산한 값이다.

```json
{"data": {"id": "5b1e7c2a-9d3f-4a6b-8c0e-2f4a6b8c0d1e", "draws": [{"item_key": "top/male_hoodie", "grade": "COMMON", "is_duplicate": false}], "points": 0, "tickets": 200, "duplicate_percent": 12.5}, "error": null, "meta": {}}
```

같은 `id`를 다시 보내면 티켓이나 포인트를 더 빼지 않고 처음 뽑은 `draws`를 돌려준다. 응답을 받지 못했으면 같은 본문으로 다시 보낸다. 한 장이라도 저장하지 못하면 모두 취소한다.

오류: `400 VALIDATION_ERROR`, `409 NOT_ENOUGH_POINTS`, `409 NOT_ENOUGH_TICKETS`, `409 PULL_ID_TAKEN`(다른 사용자의 번호이거나, 장수나 `paid_with`가 처음과 다름), `409 CHARACTER_REQUIRED`

### `POST /api/v1/realtime/tickets`

본문 없음. 입장권은 60초 동안 유효하다.

입장권을 내주면서 가챠 티켓도 준다. 오늘의 티켓과 이벤트(`config/gacha.json`의 `events`) 티켓 중 아직 받지 않은 것이다. `gacha_tickets`는 이번에 준 것이고, 없으면 빈 배열이다. 주지 못해도 입장권은 내주고, 다음에 다시 준다.

응답 `201`

```json
{"data": {"ticket": "eyJhbGciOiJIUzI1NiJ9.example.signature", "expires_in": 60, "gacha_tickets": [{"kind": "EVENT", "name": "100연 무료 뽑기", "ticket_count": 100}]}, "error": null, "meta": {}}
```

입장권 안의 값(HS256, 비밀 키 `REALTIME_TICKET_SECRET`). 저장한 위치가 없으면 `position`은 `null`이다.

```json
{"sub": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "avatar_key": "base", "skin_color": "#dea57c", "outfit": {"hair": "male_crop", "hair_color": null, "hat": null, "glasses": null, "top": "male_tee", "bottom": "male_jeans", "shoes": "male_sneakers", "laptop": "basic", "vehicle": null, "vehicle_color": null}, "position": {"map_key": "guild_hall_example", "x": 288.0, "y": 480.0, "direction": "N"}, "iat": 1797312600, "exp": 1797312660}
```

오류: `409 CHARACTER_REQUIRED`

```json
{"data": null, "error": {"code": "CHARACTER_REQUIRED", "message": "캐릭터를 먼저 만들어 주세요."}, "meta": {}}
```

### `GET /api/v1/chat-messages`

cursor 방식. `?channel_no=1&size=50&before=<next_cursor>`. `channel_no`는 필수다. 그 채널에서 나눈 대화를 맵과 상관없이 새것부터 준다. `next_cursor`는 이번에 준 것 중 가장 오래된 메시지의 보낸 시각(UTC)이고, 더 없으면 `null`이다.

```json
{"data": {"items": [{"id": "f6a7b8c9-d0e1-4f2a-b4c5-d6e7f8a9b0c1", "sender": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim"}, "channel_no": 1, "content": "안녕하세요", "sent_at": "2026-12-15T17:00:00+09:00"}]}, "error": null, "meta": {"next_cursor": null}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"channel_no": ["이 필드는 필수 항목입니다."]}}, "meta": {}}
```

## 10. 통계·상태 확인

통계는 `?from=2026-12-01&to=2026-12-15`로 기간을 정한다. 날짜는 한국 시간 기준이다. 결과가 없으면 빈 목록이다.

### `GET /api/v1/stats/technologies`

> **미구현:** 이 API는 아직 코드에 없다. 아래는 설계안이다.

`technology_id`로 한 기술만 볼 수 있다.

```json
{"data": {"items": [{"stat_date": "2026-12-14", "technology": {"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django", "aliases": ["장고"]}, "demand_post_count": 4, "supply_user_count": 11}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"from": ["to보다 늦습니다."]}}, "meta": {}}
```

### `GET /api/v1/stats/recruitment`

> **미구현:** 이 API는 아직 코드에 없다. 아래는 설계안이다.

```json
{"data": {"items": [{"stat_date": "2026-12-14", "open_post_count": 9, "created_post_count": 3, "closed_post_count": 1, "seeking_user_count": 27}]}, "error": null, "meta": {}}
```

오류: `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"to": ["날짜 형식이 아닙니다."]}}, "meta": {}}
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
- 실시간 서버는 5초까지 기다리고 다시 시도하지 않는다.

| 기능 | 메서드 | 경로 | 부르는 때 |
|---|---|---|---|
| S03 | PUT | `/internal/v1/positions` | 움직인 사람이 있으면 10초마다, 퇴장할 때 |
| S02 | GET | `/internal/v1/characters/{user_id}` | 룸에 있는 사람이 옷을 갈아입었다고 알릴 때 |
| S06 | POST | `/internal/v1/chat-messages` | 채팅 메시지마다 |
| 공부 모드 | POST | `/internal/v1/study-sessions` | 의자에 앉을 때 |
| 공부 모드 | PATCH | `/internal/v1/study-sessions/{session_id}` | 일어날 때, 앉은 채 맵을 옮기거나 나갈 때 |

파이프라인(Airflow)은 내부 API를 거치지 않고 PostgreSQL에 직접 쓴다.

### `PUT /internal/v1/positions`

여러 사람의 위치를 한 번에 저장한다. 퇴장할 때도 한 건짜리 목록으로 부른다. 저장된 것보다 `updated_at`이 오래된 값은 무시한다. 한 요청에 같은 사람이 두 번 있으면 새것만 쓴다. `saved_count`는 새로 만들거나 고친 수다.

```json
{"positions": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "map_key": "guild_hall_example", "x": 288.0, "y": 480.0, "direction": "N", "updated_at": "2026-12-15T17:00:10+09:00"}]}
```

응답 `200`. 일부만 실패해도 `200`이고 `failed`에 담는다.

```json
{"data": {"saved_count": 1, "failed": [{"user_id": "8a2d4e6f-1b3c-4d5e-8f9a-0b1c2d3e4f5a", "code": "NOT_FOUND"}]}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`

```json
{"data": null, "error": {"code": "INTERNAL_AUTH_FAILED", "message": "내부 인증에 실패했습니다."}, "meta": {}}
```

### `GET /internal/v1/characters/{user_id}`

응답 `200`. 내용은 `GET /api/v1/me/character`와 같다.

오류: `401 INTERNAL_AUTH_FAILED`, `404 NOT_FOUND`(캐릭터가 없음)

### `POST /internal/v1/chat-messages`

실시간 서버는 저장에 성공한 뒤에 같은 채널에 전달한다. 저장에 실패하면 전달하지 않고 보낸 사람에게만 `chat_failed`를 보낸다.

```json
{"sender_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "channel_no": 1, "content": "안녕하세요", "sent_at": "2026-12-15T17:00:00+09:00"}
```

응답 `201`

```json
{"data": {"id": "f6a7b8c9-d0e1-4f2a-b4c5-d6e7f8a9b0c1"}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없는 사용자)

```json
{"data": null, "error": {"code": "VALIDATION_ERROR", "message": "입력값을 확인해 주세요.", "fields": {"content": ["500자 이하여야 합니다."]}}, "meta": {}}
```

### `POST /internal/v1/study-sessions`

앉은 사람의 공부 모드를 시작한다. 끝나지 않은 기록이 있으면 버리고(0포인트) 새로 시작한다. 실시간 서버는 성공한 뒤에 룸 상태의 `seats`에 앉힌다. 실패하면 앉히지 않고 그 사람에게만 `seat_failed`(`STUDY_FAILED`)를 보낸다.

```json
{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f"}
```

응답 `201`

```json
{"data": {"id": "0d9c8b7a-6f5e-4d3c-8b2a-1f0e9d8c7b6a", "started_at": "2026-12-17T13:00:00+09:00"}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`, `404 NOT_FOUND`(없는 사용자), `409 STUDY_ALREADY_STARTED`(같은 순간에 두 번 시작)

### `PATCH /internal/v1/study-sessions/{session_id}`

공부 모드를 끝내고 포인트를 준다. `session_id`는 시작할 때 받은 `id`다. 시간은 Django가 시작과 끝의 차이로 잰다. 1분 미만은 버린다. 분당 포인트와 한 번에 인정하는 최대 시간은 `config/points.json`에 있다. 실시간 서버는 응답을 일어난 사람에게만 `study_ended`로 보낸다.

```json
{"status": "ENDED"}
```

응답 `200`

```json
{"data": {"id": "0d9c8b7a-6f5e-4d3c-8b2a-1f0e9d8c7b6a", "started_at": "2026-12-17T13:00:00+09:00", "ended_at": "2026-12-17T13:25:10+09:00", "minutes": 25, "earned_points": 25, "points": 145}, "error": null, "meta": {}}
```

오류: `401 INTERNAL_AUTH_FAILED`, `400 VALIDATION_ERROR`, `404 NOT_FOUND`, `409 STUDY_ALREADY_ENDED`(이미 끝났거나 버려진 기록)

## Django가 바깥을 부르는 곳

| 대상 | 내용 | 제한 시간 | 실패하면 |
|---|---|---|---|
| Mattermost | 사용자 확인, 가입·재설정 코드 DM | 5초 | `503` |
| Mattermost | 작성자·교육생에게 보내는 연락 DM | 5초 | `503`, 실패 기록 |
| Mattermost | 보낸 사람에게 보내는 확인 DM | 5초 | 요청은 성공, `receipt_status`가 `FAILED`, 실패 기록 |
| Airflow | `github_collection` DAG 실행, 값 `{"github_account_id": "..."}` | 5초 | 저장은 성공, 다음 정기 수집 |
| AI API | 추천, Agent | 30초. 추천 요청(`POST /recommendations`)과 Agent는 요청 전체 25초 | `503` 또는 `error` 이벤트 |

Airflow 실행 요청은 `AIRFLOW_API_URL`로 두 번 부른다. 계정은 없다.

1. `GET /auth/token` → `201`, `access_token`
2. `POST /api/v2/dags/github_collection/dagRuns`, `Authorization: Bearer <access_token>`, 본문 `{"logical_date": null, "conf": {"github_account_id": "..."}}`

## 가정

결정 질문 없이 채운 항목이다. 틀리면 고친다.

1. 필드 이름은 `snake_case`다.
2. 재발급 토큰 14일, 입장권 60초, 인증 코드 5분·5회·재요청 60초, 로그인 차단 5회·5분이다.
3. 바깥 호출 제한 시간은 위 표와 같다.
4. 내 모집글·대화 목록은 offset, 채팅 기록과 Agent 메시지는 cursor다. `size`는 기본 20(cursor는 50), 최대 100이다.
5. 탈퇴자는 `탈퇴한 사용자`로 표시한다. 비밀번호를 재설정하면 로그인 차단이 풀린다.
6. 기술 목록 추가는 데이터 마이그레이션으로만 한다(D192).
7. Agent 스트리밍은 SSE 형식이다.
8. 공모전 목록은 기본으로 개발 관련만 보여 준다.
9. 가입하면 바로 로그인한다.
10. 생성은 `201`을 쓴다. SPEC의 상태 코드에 `201`, `401`, `403`, `409`, `429`를 더했다.
11. 위치 일괄 저장은 되는 것만 저장하고, 더 오래된 위치는 버린다.
12. 채널은 모두 5개이고 채널 하나에 모든 맵이 있다. 임시값이며 `config/realtime.json`에서 바꾼다.
13. 채널 목록은 실시간 서버의 HTTP로 한 번 조회한다. 인증은 없고 인원 수만 보인다.
14. 맵은 로비(`guild_hall_example`), 열람실(`reading_room`), 카페(`cafe`) 셋, 캐릭터는 `base`와 `base_female` 둘, 시설은 `recruitment_board` 하나로 시작한다.
15. 벽과 시설은 타일 지도가 아니라 사각형 목록이다.
16. 상태 값은 룸 안의 `maps[map_key]`마다 사용자 ID를 키로 하는 `players`와 좌석 ID를 키로 하는 `seats`다.
17. 캐릭터의 `x`, `y`는 캐릭터의 가운데이고, 맵은 왼쪽 위가 0이다.
18. 공부 모드는 1분에 1포인트이고 한 번에 인정하는 시간의 상한은 없다. 아바타를 처음 만들면 60포인트를 준다. 임시값이며 `config/points.json`에서 바꾼다. 상품 가격도 임시값이다.
19. 공부 모드를 끝내는 신호를 받지 못한 기록은 다음에 시작할 때 0포인트로 버린다. 행은 남긴다.
20. AI 추천 근거의 `source_type`은 `PROFILE`, `PROFILE_PROJECT`, `GITHUB_REPOSITORY`, `GITHUB_CONTRIBUTION`, `RECRUITMENT_POST`, `CONTEST`다.

## 아직 정하지 않은 것

| 항목 | 정하는 때 |
|---|---|
| 운영 서버의 gunicorn 워커 종류와 수 | 배포 |
| 추천 개수의 상한과 기본값 | AI 구현 |
| 맵·시설의 실제 구성 | 메타버스 화면 구현 |
| 수집·임베딩 주기 | 수집 작업 |
| 데이터가 없는 날의 집계 | 집계 작업 |
