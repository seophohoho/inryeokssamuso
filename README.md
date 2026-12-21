# 인력싸무소

# 서비스 개요

## 서비스 소개

인력싸무소는 SSAFY 교육생을 대상으로 팀을 찾는 교육생과 팀원을 모집하는 교육생을 연결하는 데이터 기반 팀 매칭 플랫폼이다.

교육생은 자신의 기술 경험과 팀 참여 의사를 알리고, 원하는 조건에 맞는 팀이나 팀원을 탐색할 수 있다. 서비스는 메타버스(게임 화면)를 중심으로 이용하며, 공모전 목록·상세는 일반 웹 화면에서도 볼 수 있다. 메타버스에서는 다른 교육생과 실시간으로 교류할 수 있다.

## 문제 정의

SSAFY 교육생끼리 팀을 구성할 때, 특히 다른 반 교육생처럼 접점이 적거나 친분이 없는 경우 서로의 기술 역량, 프로젝트 경험, 관심 분야, 팀 참여 의사를 파악하기 어렵다.

이로 인해 교육생은 자신과 적합한 팀원을 찾기 위해 직접 수소문하고 개별적으로 연락해야 하며, 탐색 과정에서 많은 시간과 노력이 소요된다. 또한 접점이 부족한 교육생에게 먼저 연락해야 한다는 심리적 부담도 존재한다.

이러한 문제를 해결하기 위해 교육생의 프로필과 개발 활동 데이터를 기반으로 적합한 팀원을 탐색하고 추천받을 수 있으며, 교육생 간의 자연스러운 교류와 팀 구성을 지원하는 서비스를 제공하고자 한다.

## 타당성 검토

### 수요 타당성

SSAFY 교육 과정에서는 매 기수 2학기에 다른 반 교육생들과 팀을 구성하여 프로젝트를 진행해야 한다. 이에 따라 기존에 접점이 부족했던 교육생들과 협업할 기회가 발생하며, 자신과 적합한 팀원을 탐색해야 하는 상황이 주기적으로 발생한다.

이러한 교육 과정의 특성을 고려할 때, 팀 및 팀원 탐색을 지원하는 서비스에 대한 일정 수준의 수요가 존재할 것으로 판단된다.

### <b>운영 타당성</b>

SSAFY 교육생이라는 명확한 서비스 대상과 공통된 교육 환경을 기반으로 초기 이용자를 확보할 수 있는 가능성이 있다. 다만 서비스의 실질적인 활용을 위해서는 충분한 이용자 확보와 프로필 등록, 지속적인 정보 갱신을 유도할 필요가 있다.

# 기능과 화면

## 사용자 스토리 및 수용 조건

### 사용자 스토리 1. 팀을 찾는 교육생

SSAFY 교육생 A씨는 2학기 프로젝트를 앞두고 자신과 함께할 팀을 찾고 있다. 백엔드 개발에 관심이 있으며, 자신이 보유한 기술을 활용할 수 있는 프로젝트에 참여하고 싶다. 그러나 다른 반 교육생들과의 접점이 부족하여 어떤 팀이 팀원을 모집하고 있는지, 자신의 역량과 관심 분야에 적합한 팀은 어디인지 파악하기 어렵다.

A씨는 인력싸무소에 자신의 기술 스택, 프로젝트 경험, 관심 분야 및 팀 참여 의사를 등록한다. 이후 팀원 모집글을 탐색하던 중 자신의 역량과 관심 분야에 적합한 팀을 발견하고, 해당 모집자에게 Mattermost 연락을 보내 참여 의사를 전달한다. 이후 모집자와 Mattermost에서 팀 구성에 대한 논의를 진행한다.

### 수용 조건

- 교육생은 자신의 역량, 관심 분야 및 팀 참여 의사를 등록하고 수정할 수 있다.
- 교육생은 현재 팀원을 모집하고 있는 팀을 확인할 수 있다.
- 교육생은 자신이 원하는 조건에 따라 팀을 탐색할 수 있다.
- 교육생은 프로젝트 내용과 팀원 모집 조건을 확인할 수 있다.
- 교육생은 관심 있는 팀의 모집자에게 Mattermost 연락을 보내 참여 의사를 전달할 수 있다.

### <b>사용자 스토리 2. 팀원을 모집하는 교육생</b>

SSAFY 교육생 B씨는 2학기 프로젝트를 위해 팀을 구성하고 있다. 함께할 교육생을 일부 확보했지만, 프로젝트에 필요한 프론트엔드 개발자를 추가로 모집해야 하는 상황이다. 그러나 다른 교육생들과의 접점이 부족하여 필요한 역량을 갖춘 교육생이 누구인지, 현재 팀을 구하고 있는지 파악하기 어렵다.

B씨는 인력싸무소에 프로젝트 내용과 필요한 팀원의 조건을 담은 모집글을 등록한다. 이후 원하는 조건에 맞는 교육생을 직접 탐색하거나 모집 조건에 적합한 교육생을 추천받는다. 각 교육생의 기술 역량, 프로젝트 경험, 관심 분야 및 팀 참여 의사를 확인한 뒤, 프로젝트에 적합하다고 판단한 교육생에게 Mattermost 연락을 보내 팀 합류를 제안한다.

또한 자신의 모집글을 보고 연락한 교육생의 정보를 확인하고, 함께할 팀원을 결정하기 위한 논의를 진행한다.

### <b>수용 조건</b>

- 교육생은 프로젝트 내용과 모집 조건을 포함한 팀원 모집글을 등록하고 수정할 수 있다.
- 교육생은 팀원 모집 상태를 변경할 수 있다.
- 교육생은 희망 직무, 보유 기술 스택, 관심 분야 및 팀 참여 상태 등의 조건에 따라 다른 교육생을 탐색할 수 있다.
- 교육생은 다른 교육생의 기술 역량, 프로젝트 경험, 관심 분야 및 팀 참여 의사를 확인할 수 있다.
- 교육생은 모집 조건에 적합한 교육생을 추천받고 추천 근거를 확인할 수 있다.
- 교육생은 팀을 구하는 교육생에게 Mattermost 연락을 보내 팀 합류를 제안할 수 있다.
- 교육생은 자신이 보낸 연락의 전달 결과를 확인할 수 있다.
- 교육생은 자신의 모집글을 보고 보낸 연락을 Mattermost로 받고, 보낸 교육생과 팀 합류를 논의할 수 있다.

## 화면 와이어프레임

[docs/WIREFRAMES.md](docs/WIREFRAMES.md)

## 사용자 흐름

```mermaid
flowchart LR
    start([서비스 접속]) --> signup[회원가입<br/>Mattermost 인증]
    start --> login[로그인]
    signup --> onboard[게임 안 온보딩<br/>프로필·아바타]
    onboard --> lobby[메타버스 로비]
    login --> lobby

    lobby --> activity[공모전 게시판]
    lobby --> post[팀 모집글 게시판]
    lobby --> search[교육생 게시판]
    lobby --> agent[안내원 AI Agent]
    activity --> post

    agent --> search
    post --> request[Mattermost 연락 보내기]
    search --> request
    request --> contact[팀 구성 논의]
    contact --> team([팀 구성])

    ext[공모아뷰 RSS] -.-> collect[주기적 수집<br/>및 가공]
    collect -.-> activity

    github[GitHub API] -.-> dev[개발 활동<br/>주기적 수집]
    dev -.-> update[프로필 데이터<br/>갱신]
    update -.-> search
    update -.-> agent

    classDef user fill:#ffec99,stroke:#333,color:#000
    classDef system fill:#e9ecef,stroke:#333,color:#000
    classDef goal fill:#b2f2bb,stroke:#333,color:#000
    class start,signup,login,onboard,lobby,activity,post,search,agent,request,contact user
    class ext,collect,github,dev,update system
    class team goal
```

## <b>MoSCoW</b>

### Must Have — 필수 기능

| ID | 분류 | 기능 | 핵심 내용 |
| --- | --- | --- | --- |
| M01 | 회원 | 회원가입·로그인 | SSAFY 교육생 인증 |
| M02 | 프로필 | 프로필 등록·수정 | 기술, 프로젝트, 관심 분야 |
| M03 | 프로필 | 팀 참여 상태 | 등록·변경 |
| M04 | 모집 | 모집글 관리 | 등록·조회·수정·삭제·마감 |
| M05 | 탐색 | 팀 탐색 | 모집글 검색·필터 |
| M06 | 탐색 | 교육생 탐색 | 교육생 검색·필터 |
| M07 | 연락 | Mattermost 연동 | 연락 DM 전달 |
| M08 | 데이터 | 공모전·행사 수집 | 주기 수집 |
| M09 | 데이터 | 데이터 가공 | 분류, 추출, 요약 |
| M10 | 데이터 | GitHub API 연동 | 공개 활동 수집·갱신 |
| M11 | 탐색 | 공모전·행사 탐색 | 조회·검색 |
| M12 | 모집 | 외부 활동 기반 모집 | 공모전으로 모집글 등록 |
| M13 | AI | RAG 팀원 추천 | 직무·기술 조건 + 근거. 벡터는 소개·프로젝트, GitHub는 기술 보강·근거. 안내원 Agent로 이용 |
| M14 | AI | 자연어 탐색 Agent | 교육생 검색, 팀원 추천, 공모전 검색 |
| M15 | 데이터 | 실시간 처리 | 위치·채팅 저장 |
| M16 | 데이터 | 저장·검색 | PostgreSQL + Elasticsearch. 별도 장기 보관 없음 |
| M17 | 인터페이스 | 일반 웹 | 로그인, 가입, 비밀번호 재설정, 공모전 |

### Should Have — 중요 기능

| ID | 분류 | 기능 | 핵심 내용 |
| --- | --- | --- | --- |
| S01 | 인터페이스 | 메타버스 모드 | Phaser 2D 공간 |
| S02 | 메타버스 | 캐릭터 생성·이동 | 공간 탐색 |
| S03 | 메타버스 | 실시간 동기화 | 접속 상태·위치 |
| S04 | 메타버스 | 시설 상호작용 | 시설로 서비스 기능 이용 |
| S05 | 메타버스 | 사용자 상호작용 | 프로필 조회·연락 |
| S06 | 메타버스 | 실시간 채팅 | 접속자 간 대화 |
| S07 | AI | 개인화 팀 추천 | **일부:** API만 있음, 화면 미연결 |
| S08 | AI | 외부 활동 추천 | **일부:** API만 있음, 화면 미연결 |
| S09 | 알림 | Mattermost 알림 | 연락 시 DM |

### Could Have — 선택 기능

| ID | 분류 | 기능 | 핵심 내용 |
| --- | --- | --- | --- |
| C01 | 메타버스 | 캐릭터 커스터마이징 | 외형·코스튬 |
| C02 | 메타버스 | 추가 공간 | 소통·팀 활동 공간 |
| C03 | 프로필 | 개발 활동 시각화 | GitHub 추이, 기술 사용 |

### Won't Have — 제외 기능

| ID | 분류 | 기능 |
| --- | --- | --- |
| W01 | 메타버스 | 전투 시스템 |
| W02 | 메타버스 | 레벨·경험치 |
| W03 | 메타버스 | 사용자 간 거래 (공부 포인트·상점은 제공) |
| W04 | 소통 | 음성·화상 채팅 |
| W05 | 프로젝트 | 일정·업무 관리 도구 |
| W06 | 프로젝트 | 소스 코드 관리 |
| W07 | 플랫폼 | 외부 사용자 가입 |
| W08 | 플랫폼 | 네이티브 앱 |

# 데이터 설계

## 데이터 소스 확인

```mermaid
flowchart LR
  input["교육생 입력"] --> api["Django API"]
  mm["Mattermost"] <--> api
  meta["메타버스"] --> rt["Colyseus"] --> api
  gh["GitHub API"] --> air["Airflow 주기 배치"]
  rss["공모아뷰 RSS·상세"] --> air
  api --> pg[("PostgreSQL<br/>기준 데이터")]
  air --> pg
  air -->|"임베딩·색인"| es[("Elasticsearch")]
  pg --> air
  pg --> use["화면 조회"]
  es --> ai["AI 추천·Agent"]
```

### 데이터 소스 목록

| 데이터 소스 | 수집 방식 | 주요 수집 항목 | 활용 | 관련 ID |
| --- | --- | --- | --- | --- |
| 교육생 입력 | 서비스 입력 | 기술, 희망 직무, 프로젝트, 관심 분야, 참여 의사 | 프로필, 검색, 추천 | M02\~M06 |
| GitHub | REST, GraphQL | 사용자 ID, 공개 저장소, 1년 잔디 | 프로필, 시각화, 추천 | M10, M13, C03 |
| 외부 공모전·행사 | RSS, 상세 페이지 | 제목, 링크, 분류, 설명, 주최, 기간, 대상, 지역, 혜택 | 탐색, 모집글 | M08, M09, M11, M12 |
| 팀 모집·연락 | 서비스 입력·이벤트 | 모집 조건, 연락 기록 | 팀 구성 | M04, M07 |
| Mattermost | 웹훅, 슬래시 커맨드 | 사용자 ID·아이디, 발송 결과 | 인증, 연락 | M01, M07 |
| 메타버스 | 실시간 접속 | ID, 좌표, 방향, 방 | 동기화 | S02, S03 |

### GitHub 데이터 소스 확인

| API | 수집 필드 | 목적 |
| --- | --- | --- |
| <code>GET /users/{username}</code> | <code>id</code>, <code>login</code> | 계정 식별 |
| <code>GET /users/{username}/repos</code> | <code>id</code>, <code>name</code>, <code>description</code>, <code>language</code>, <code>topics</code>, <code>html_url</code>, <code>pushed_at</code>, <code>fork</code>, <code>archived</code> | 프로젝트·기술·최근 활동 |
| <code>POST /graphql</code> | <code>contributionDays.date</code>, <code>contributionCount</code> | 1년 잔디 |

#### GitHub 저장소 목록 조회

연동한 계정의 공개 저장소를 받아 프로필의 기술 스택과 프로젝트 정보를 갱신한다.

##### 기본 정보

| 메서드 | URL | 인증 방식 |
| --- | --- | --- |
| `GET` | `https://api.github.com/users/{username}/repos` | Bearer 토큰 |

##### 요청

| 헤더 | 값 |
| --- | --- |
| `Authorization` | `Bearer ${GITHUB_TOKEN}` |
| `Accept` | `application/vnd.github+json` |
| `X-GitHub-Api-Version` | `2022-11-28` |

| 파라미터 | 위치 | 타입 | 설명 |
| --- | --- | --- | --- |
| `username` | 경로 | String | 연동한 GitHub 아이디 |
| `per_page` | 쿼리 | Integer | 페이지당 개수. 100으로 요청 |
| `page` | 쿼리 | Integer | 페이지 번호. 받은 개수가 100 미만이면 종료 |

##### 응답

저장소 객체 배열에서 수집하는 필드.

| 이름 | 타입 | 설명 | 저장 컬럼 (`github_repositories`) |
| --- | --- | --- | --- |
| `id` | Integer | 저장소 ID | `github_repo_id` |
| `name` | String | 저장소 이름 | `name` |
| `description` | String, null | 설명 | `description` |
| `language` | String, null | 주 사용 언어 | `primary_language` |
| `topics` | String[] | 주제 태그 | `topics` |
| `html_url` | String | 저장소 주소 | `html_url` |
| `pushed_at` | Datetime, null | 마지막 push 시각 (ISO 8601) | `pushed_at` |
| `fork` | Boolean | 포크 여부 | `is_fork` |
| `archived` | Boolean | 보관 여부 | `is_archived` |

`private`가 `true`인 저장소는 저장하지 않는다. 포크·보관 저장소의 기술은 프로필에 반영하지 않는다.

##### 예제

요청

```bash
curl -G "https://api.github.com/users/octocat/repos" \
  -d "per_page=100" -d "page=1" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28"
```

응답 (저장소 1건, 수집 필드만. 2026-12-21 실제 값)

```json
[
  {
    "id": 18221276,
    "name": "git-consortium",
    "description": "This repo is for demonstration purposes only.",
    "language": null,
    "topics": [],
    "html_url": "https://github.com/octocat/git-consortium",
    "pushed_at": "2024-07-12T15:04:33Z",
    "fork": false,
    "archived": false
  }
]
```

##### 에러

| 상태 코드 | 원인 | 처리 |
| --- | --- | --- |
| 401 | 토큰 거부 | 전체 수집 중단 |
| 429, 403(남은 한도 0 또는 `Retry-After`) | 호출 한도 초과 | 전체 수집 중단, 다음 주기로 넘김 |
| 404 | 계정 없음 | 해당 계정만 실패 기록 |
| 403(그 외) | 권한 없음 | 해당 계정만 실패 기록 |
| 5xx, 시간 초과(10초) | GitHub 장애 | 실패 기록, 5개 계정 연속이면 중단 |

#### GitHub 잔디 조회

연동한 계정의 최근 1년 일별 기여 횟수를 받는다.

##### 기본 정보

| 메서드 | URL | 인증 방식 |
| --- | --- | --- |
| `POST` | `https://api.github.com/graphql` | Bearer 토큰 (필수) |

##### 요청

헤더는 저장소 목록 조회와 같고 `Content-Type: application/json`을 더한다.

| 본문 필드 | 타입 | 설명 |
| --- | --- | --- |
| `query` | String | 잔디를 조회하는 GraphQL 쿼리 |
| `variables.login` | String | 연동한 GitHub 아이디 |

##### 응답

| 이름 (`data.user.contributionsCollection.contributionCalendar` 아래) | 타입 | 설명 | 저장 컬럼 (`github_daily_contributions`) |
| --- | --- | --- | --- |
| `weeks[]` | Week[] | 주 단위 묶음 | |
| `weeks[].contributionDays[].date` | Date | 날짜 | `contributed_on` |
| `weeks[].contributionDays[].contributionCount` | Int | 그날의 기여 횟수 | `contribution_count` |

##### 예제

요청

```bash
curl "https://api.github.com/graphql" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"query": "query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }", "variables": {"login": "octocat"}}'
```

응답 (형식 예시. 실제 호출 값이 아니다)

```json
{"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
  {"contributionDays": [
    {"date": "2026-12-20", "contributionCount": 0},
    {"date": "2026-12-21", "contributionCount": 3}
  ]}
]}}}}}}
```

##### 에러

GraphQL은 `200` 응답의 `errors[].type`으로도 오류를 알린다. HTTP 상태 코드 처리는 저장소 목록 조회와 같다.

| `errors[].type` | 처리 |
| --- | --- |
| `RATE_LIMITED`, `RATE_LIMIT` | 전체 수집 중단, 다음 주기로 넘김 |
| `NOT_FOUND` | 해당 계정만 실패 기록 |
| `FORBIDDEN`, `INSUFFICIENT_SCOPES` | 해당 계정만 실패 기록 |
| 그 외 | 실패 기록, 5개 계정 연속이면 중단 |

### GitHub 요청 한도 확인 결과

2026-12-15, 토큰 없이 공개 계정(octocat)으로 호출.

| 확인 항목 | 결과 |
| --- | --- |
| 비인증 REST 한도 | 시간당 60회 |
| <code>/users/{username}</code> | 1회 소모 |
| <code>/users/{username}/repos</code> | 페이지(100개)당 1회 소모 |
| 비인증 GraphQL | 한도 0 (403) |
| 검색 API | 시간당 10회, 미사용 |
| 계정 1개 비용 | REST 최소 2회 + GraphQL 1회 → 개인 PAT 필수 (D93) |
| 인증 시 한도 | **미확인.** 문서상 REST 5000회, GraphQL 5000점/시간 |
| GraphQL 점수·토큰 권한 | **미확인** |
| 한도 소진 시 | 다음 주기로 넘김 (D94, [FAILURE.md](docs/FAILURE.md)) |

### 외부 공모전·행사 데이터 소스 확인

| 확인 항목 | 결과 (기획 당시) |
| --- | --- |
| 후보 수집처 | 공모아뷰 RSS, 이용 조건이 명시된 주최기관 API/RSS |
| 접근 방법 | curl로 RSS XML 확인 |
| 제공 범위 | 최신 100건 혼합 피드, 발췌본에서 13건 확인 |
| 확인 필드 | title, link, guid, category, description, pubDate |
| 현재 | 상세 페이지에서 대상, 분야, 지역, 활동 기간, 혜택·상금 추가 수집 |

### 공모전 RSS 수집

공모전 공고를 6시간마다 받아 원본을 저장한 뒤 정제, 분류, 상세 보강한다.

#### 기본 정보

| 메서드 | URL | 인증 방식 |
| --- | --- | --- |
| `GET` | `https://www.gongmoaview.com/rss.xml` | 없음 |

#### 요청

| 헤더 | 값 |
| --- | --- |
| `User-Agent` | `ssafy-team-matching-collector` |

파라미터는 없다.

#### 응답

`item` 가운데 `link` 경로가 `/contests/`로 시작하는 것만 저장한다. 원본은 `contest_raw_items.payload`에 두고, 정제해서 `contests`에 넣는다.

| XML 필드 | 타입 | 설명 | 저장 컬럼 (`contests`) |
| --- | --- | --- | --- |
| `title` | String | 공고 제목 | `source_title` |
| `link` | String | 공모아뷰 주소 (공식 공고 주소 아님) | `source_url` |
| `guid` | String | 원본 식별자, 중복 판단 | `contest_raw_items.external_key` |
| `category` | String | 원본 분류 | `source_category` |
| `description` | String | 주최, 접수 기간, 상금 요약 | `source_description` |
| `pubDate` | RFC 822 Datetime | 게시 시각 (접수일 아님) | `source_published_at` |

상세 페이지에서 추가로 가져오는 값:

| 페이지 항목 | 저장 컬럼 (`contests`) |
| --- | --- |
| 대상 | `eligibility` |
| 분야 | `field_raw`, `field` |
| 지역 | `region_raw`, `region` |
| 활동 기간 | `activity_period` |
| 혜택·상금 | `prize` |

#### 예제

요청

```bash
curl -A "ssafy-team-matching-collector" "https://www.gongmoaview.com/rss.xml"
```

응답 (item 1건. 2026-12-21 실제 값)

```xml
<item>
  <title>2027년 혜안재단 제2기 미래장학생 모집</title>
  <link>https://www.gongmoaview.com/contests/100073810-2027%EB%85%84-%ED%98%9C%EC%95%88%EC%9E%AC%EB%8B%A8-%EC%A0%9C2%EA%B8%B0-%EB%AF%B8%EB%9E%98%EC%9E%A5%ED%95%99%EC%83%9D-%EB%AA%A8%EC%A7%91</link>
  <guid isPermaLink="true">https://www.gongmoaview.com/contests/100073810-2027%EB%85%84-%ED%98%9C%EC%95%88%EC%9E%AC%EB%8B%A8-%EC%A0%9C2%EA%B8%B0-%EB%AF%B8%EB%9E%98%EC%9E%A5%ED%95%99%EC%83%9D-%EB%AA%A8%EC%A7%91</guid>
  <category>공모전</category>
  <description>주최 재단법인 혜안재단 · 접수 2026.12.14 ~ 2027.01.20 · 상금 상금(총상금 : 400만원)</description>
  <pubDate>Mon, 21 Dec 2026 16:40:00 +0900</pubDate>
</item>
```

#### 에러

| 상황 | 처리 |
| --- | --- |
| 요청 실패, XML 해석 실패 | 실행을 실패로 기록, 5분 간격 2회 재시도 |
| 공고가 0건이거나 하나도 저장 못 함 | 실행을 실패로 기록 |
| 항목에 `guid`·`title`·`link` 없음 | 그 항목만 실패로 세고 계속 |

## 저장 구조

### ERD

PK, FK, 유니크 컬럼만 표시. 전체 컬럼과 제약은 [ERD.md](docs/ERD.md).

#### 계정·프로필·기술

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

#### 모집·알림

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

#### 메타버스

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
    }
    drink_orders {
        uuid id PK
        uuid user_id FK
    }
```

#### AI 추천·Agent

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

#### 활동 로그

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

#### 외부 원천(raw)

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

#### GitHub·공모전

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

#### 일별 집계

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

### Elasticsearch

| 인덱스 | 대상 | 용도 |
| --- | --- | --- |
| `students` | 교육생 | 검색, 벡터 추천 |
| `recruitment_posts` | 모집글 | 검색, 벡터 추천 |
| `contests` | 공모전 | 검색, 벡터 추천 |

대상 1건 = 문서 1개 + 벡터 1개. 한국어는 nori(`decompound_mode: none`). [SEARCH.md](docs/SEARCH.md)

### PostgreSQL

| 구분 | 테이블 | 저장 내용 |
| --- | --- | --- |
| 계정·프로필·기술 | `users`, `refresh_tokens`, `mattermost_verifications`, `profiles`, `profile_projects`, `technologies`, `technology_aliases`, `profile_technologies` | 계정, 소속, 직무, 관심 분야, 프로젝트, 기술 |
| 모집·연락 | `recruitment_posts`, `recruitment_post_technologies`, `notification_logs` | 모집글, 발송 기록 |
| 메타버스 | `characters`, `character_positions`, `chat_messages`, `study_sessions`, `point_transactions`, `drink_orders` | 아바타, 위치, 채팅, 공부, 포인트, 음료 |
| 추천·Agent | `recommendation_requests`, `recommendation_items`, `agent_conversations`, `agent_messages` | 요청, 근거, 대화 |
| 활동 로그·집계 | `search_events`, `profile_view_events`, `post_view_events`, `contest_view_events`, `mode_switch_events`, `facility_interaction_events`, `daily_technology_stats`, `daily_recruitment_stats` | 테이블만 있음 (기록·집계 없음) |
| 외부 원본 | `collection_runs`, `contest_raw_items`, `github_raw_items` | 실행 기록, 원본(JSONB) |
| GitHub 연동 | `github_accounts`, `github_authorizations` | 연동 계정, 대기 인증 |
| 가공 | `contests`, `contest_technologies`, `github_repositories`, `github_daily_contributions`, `github_repository_technologies` | 공모전, 저장소, 잔디 |

### 데이터 결측 및 실패 시 처리

| 상황 | 처리 |
| --- | --- |
| 값 없음 | `null` 유지, 채워 넣지 않음 |
| 항목 일부 실패 | 나머지 저장, 실패 수 기록 |
| 재수집 | 원본을 최신값으로 덮어씀 (D12) |
| 삭제 | 행은 남기고 삭제 표시 |

# 데이터 처리와 서비스 구성

## 처리 방식

```mermaid
flowchart LR
  ext["GitHub, 공모전 RSS"] --> air["Airflow"]
  air -->|"수집·정제"| pg[("PostgreSQL")]
  air -->|"임베딩·색인"| es[("Elasticsearch")]
  rt["Colyseus"] -->|"위치·채팅 /internal/v1"| api["Django"]
  api --> pg
```

| 구분 | 기술 |
| --- | --- |
| 사용 | Airflow, Elasticsearch, PostgreSQL |
| 미사용 | Kafka, Flink, Spark, Hadoop, Kibana |
| 미구현 | 일별 통계 집계 |

## 저장소 역할

| 저장소 | 두는 것 | 두지 않는 것 |
| --- | --- | --- |
| PostgreSQL | 원본, 이력 (통계 테이블은 빈 상태) | 임베딩 벡터 |
| Elasticsearch | 검색용 복사본, 벡터 (벡터는 여기에만) | 원본 |
| 실시간 서버 메모리 | 룸 상태 | 영속 데이터 |
| 브라우저 쿠키 | 인증 토큰 2개 (HttpOnly) | |

## 실패 처리

| 항목 | 방식 |
| --- | --- |
| 실행 기록 | `collection_runs` |
| 실패 시 기존 데이터 | 삭제하지 않음 |
| 알림 | Airflow 화면 |

[FAILURE.md](docs/FAILURE.md)

## 구성도

```mermaid
flowchart LR
  Browser["브라우저"] --> Nginx["Nginx"]
  Nginx -->|"/"| Client["client<br/>Vue, Phaser"]
  Nginx -->|"/api, /admin, /static"| Api["api<br/>Django"]
  Nginx -->|"/realtime"| Realtime["realtime<br/>Colyseus"]
  Realtime -->|"/internal/v1"| Api
  Api --> PG[("PostgreSQL")]
  Api -->|"검색 조회"| ES[("Elasticsearch")]
  Api -->|"DAG 실행 요청"| Airflow["airflow"]
  Api --> MM["Mattermost 웹훅"]
  Api --> AI["AI API"]
  Airflow --> PG
  Airflow -->|"색인"| ES
  Airflow --> GH["GitHub API"]
  Airflow --> RSS["공모전 RSS"]
  Airflow --> AI
```

[배포 구성](docs/ARCHITECTURE.md#배포-구성) · [화면 구성](docs/WIREFRAMES.md)

# API 명세

[API.md](docs/API.md)

## REST 규칙

| 항목 | 규칙 |
| --- | --- |
| 주소 | 화면 `/api/v1`, 내부 `/internal/v1` (외부 차단) |
| 메서드 | `GET` 조회, `POST` 생성, `PUT`·`PATCH` 수정, `DELETE` 삭제 |
| 형식 | JSON, `snake_case`, UUID, ISO 8601. Agent 메시지만 스트리밍 |
| 응답 봉투 | `data`, `error`, `meta` |
| 상태 코드 | 200, 201, 400, 401, 403, 404, 409, 429, 503 |
| 결과 없음 | 목록 `200` + 빈 배열, 단건 `404` |
| 인증 | `HttpOnly` 쿠키 JWT(5분) + 재발급 토큰(14일), 변경 요청은 `X-CSRFToken` |
| 페이지 | `page`·`size`, 채팅·Agent 메시지는 cursor |

## 응답 예시

명세의 예시이며 실제 응답은 아니다.

<details>
<summary>교육생 탐색 <code>GET /api/v1/students</code></summary>

```json
{"data": {"items": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

</details>

<details>
<summary>팀원 추천 <code>POST /api/v1/recommendations</code></summary>

```json
{"kind": "TEAMMATE", "conditions": {"roles": ["백엔드"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}, "include_similar": false, "size": 5}
```

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [{"rank": 1, "match_type": "EXACT", "score": 0.87, "reason": "Django 저장소를 최근까지 운영했고 팀을 구하는 중입니다.", "evidence": [{"source_type": "GITHUB_REPOSITORY", "source_id": "f0e1d2c3-b4a5-4968-8776-655443322110", "excerpt": "books: 도서 추천"}], "student": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}}], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
```

</details>

<details>
<summary>연락 <code>POST /api/v1/recruitment-posts/{post_id}/contacts</code></summary>

```json
{"data": {"notification_status": "SENT"}, "error": null, "meta": {}}
```

</details>

<details>
<summary>오류</summary>

```json
{"data": null, "error": {"code": "AI_UNAVAILABLE", "message": "추천을 잠시 사용할 수 없습니다."}, "meta": {}}
```

</details>

## API별 조회 데이터

| 화면 기능 | API | 읽고 쓰는 데이터 | 값을 만드는 작업 | 결과 없음·오류 |
| --- | --- | --- | --- | --- |
| 프로필 | `GET`·`PUT`·`PATCH /me/profile` | `profiles`, `profile_projects`, `profile_technologies` | 입력, GitHub 수집 | 400 |
| 교육생 탐색 | `GET /students` | `users`, `profiles`, `profile_technologies` | 즉시 반영 | 빈 목록, 400 |
| 교육생 상세 | `GET /students/{user_id}` | 프로필, `github_accounts`, `github_repositories`, `github_daily_contributions` | `github_collection` (03:00, 연동 직후) | 404 |
| 모집글 | `/recruitment-posts` | `recruitment_posts`, `recruitment_post_technologies` | 입력 | 빈 목록, 400, 404 |
| 연락 | `POST …/contacts` | `notification_logs`, 웹훅 | 즉시 발송 | 404, 409, 503 |
| 공모전 | `GET /contests`, `/contests/{contest_id}` | `contests`, `contest_technologies` | `contest_rss_collection` (6시간) | 빈 목록, 404 |
| 추천 | `POST /recommendations` | ES 3개 인덱스, `recommendation_requests`, `recommendation_items`, AI API | 색인 DAG 3개 (1분) | 빈 목록, 404, 503 |
| Agent | `/agent/conversations` | `agent_conversations`, `agent_messages`, ES, AI API | 위와 같음 | 404, 503 |
| 캐릭터·채팅 | `/me/character`, `/chat-messages` | `characters`, `character_positions`, `chat_messages` | 실시간 서버가 저장 | 404 |

게시판 목록은 PostgreSQL, 추천·Agent만 Elasticsearch를 읽는다. 화면의 추천은 Agent를 통한 팀원 추천뿐이다.

# 구현 계획과 결정 기록

## 일정 파악

```mermaid
gantt
  dateFormat YYYY-MM-DD
  axisFormat %m/%d
  section 기획
  기획 정리                 :2026-12-11, 2026-12-15
  section 데이터
  공모전 수집·가공          :2026-12-15, 1d
  공모전 상세 확장          :2026-12-17, 2026-12-20
  데이터 품질               :2026-12-21, 1d
  section 서비스
  기반 구성·회원            :2026-12-15, 1d
  프로필·탐색·모집·GitHub   :2026-12-17, 1d
  게시판·연락               :2026-12-18, 1d
  인증 강화·화면            :2026-12-20, 1d
  게시판 조회 개선          :2026-12-20, 2026-12-22
  section 메타버스·AI
  온보딩·메타버스 홈        :2026-12-16, 2026-12-18
  게임 온보딩·실시간        :2026-12-19, 1d
  RAG 추천·Agent            :2026-12-19, 1d
```

| 날짜 | 구현 | 방식 |
| --- | --- | --- |
| 12/15 | 기반, 회원 | 계약(ERD·API) 우선, Docker Compose, 인증 API·화면 |
| 12/15 | 공모전 | RSS 수집 → 정제 → LLM 분류 → 색인, 목록·상세 API |
| 12/16~17 | 온보딩, 홈 | NPC 온보딩, Phaser 길드 홀, 상점·옷차림·공부 API |
| 12/17 | 프로필, 탐색, 모집, GitHub | API, 색인 동기화, 저장소·잔디 수집 |
| 12/17~19 | 공모전 상세 | 상세 페이지 수집, LLM 요약, 임베딩 |
| 12/18 | 게시판, 연락 | 게임 게시판 API 연결, Mattermost 연락, 안내원 챗봇, 공부 좌석 |
| 12/19 | 온보딩, 실시간 | 게임 씬 온보딩, 열람실·카페, Colyseus 이동·채팅 |
| 12/19 | 추천, Agent | 임베딩 검색(정확 일치 우선) + 근거, Agent 도구 호출 |
| 12/20 | 인증, 화면 | GitHub OAuth, 슬래시 커맨드 인증, 채널 선택, 탈것, 기술 별칭 |
| 12/20~21 | 게시판 조회 | 목록을 PostgreSQL에서 읽기 |
| 12/21 | 품질, 배포 | 분류 프롬프트 보강, 중복 공고 방지, GitLab 미러링 |

## 작업 순서

```mermaid
flowchart LR
  s1["1 계약·환경"] --> s2["2 회원·프로필"] --> s4["4 모집·탐색·연락"] --> s5["5 GitHub·색인"] --> s6["6 RAG·Agent"]
  s1 --> s3["3 공모전"] --> s6
  s2 --> s7["7 메타버스·실시간"]
```

| 순서 | 작업 | 담당 | 완료 기준 | 상태 |
| --- | --- | --- | --- | --- |
| 1 | ERD, API 계약, 실행 환경 | 이호섭 | 명령 한 번으로 전체 기동 | 완료 |
| 2 | 회원, 프로필, 참여 상태 | 이호섭 | 프로필·참여 의사 등록·수정 | 완료 |
| 3 | 공모전 수집·가공·탐색 | 정소향 | 개발 여부·요약이 목록·상세에 표시 | 완료 |
| 4 | 모집글, 탐색, 연락 | 이호섭 | 찾은 상대에게 DM 전달 | 완료 |
| 5 | GitHub 연동, 색인 | 이호섭 | 저장소·잔디가 프로필에 표시 | 완료 |
| 6 | RAG 추천, Agent | 정소향 | 추천마다 근거 표시 | 완료 |
| 7 | 메타버스, 동기화·채팅 | 이호섭 | 같은 채널에서 이동·채팅 공유 | 완료 |

## 변경 기록

전체: [DECISIONS.md](docs/DECISIONS.md)

| 결정일 | 변경 | 이유 | 영향 |
| --- | --- | --- | --- |
| 12/15 | 발송: 봇 → incoming webhook (D96) | 봇 승인 대기 없음 | 보내기만 가능 |
| 12/18 | 참여 요청·합류 제안 → Mattermost 연락 (D196) | 논의를 Mattermost에서 | 기능·테이블 삭제, 연락 API |
| 12/19 | 온보딩: 웹 → 게임 | 가입 직후부터 메타버스 | 아바타 단계 추가 |
| 12/20 | GitHub 연동: OAuth (D450, D451) | 본인 계정만 연결 | `github_authorizations` 추가 |
| 12/20 | 인증 코드: 슬래시 커맨드 (D461) | 오입력 시 타인에게 발송됨 | 인증 API·화면 |
| 12/20~21 | 게시판 목록: PostgreSQL (D419, D464) | 색인이 멈춰도 새 글 표시 | 교육생·모집글·공모전 |
