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

인력싸무소의 핵심 목적인 SSAFY 교육생 간 팀 구성을 중심으로 우선순위를 설정한다. 일반 웹과 메타버스, 외부 데이터 수집 및 AI 추천 기능을 함께 고려한다. 상세 설명은 현재 코드 기준이며, 계획과 다른 항목에는 **일부** 또는 **미구현**을 표시했다.

### Must Have — 필수 기능

| ID  | 분류       | 기능                   | 상세 설명                                                                                                                                   |
| --- | ---------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| M01 | 회원       | 회원가입 및 로그인     | SSAFY 교육생 인증 및 서비스 이용                                                                                                            |
| M02 | 프로필     | 프로필 등록 및 수정    | 기술 스택, 프로젝트 경험, 관심 분야 등 관리                                                                                                 |
| M03 | 프로필     | 팀 참여 상태 관리      | 팀 참여 의사 등록 및 변경                                                                                                                   |
| M04 | 모집       | 팀원 모집글 관리       | 모집글 등록, 조회, 수정, 삭제 및 마감                                                                                                       |
| M05 | 탐색       | 팀 탐색                | 조건에 맞는 팀 모집글 검색 및 필터링                                                                                                        |
| M06 | 탐색       | 교육생 탐색            | 조건에 맞는 교육생 검색 및 필터링                                                                                                           |
| M10 | 연락       | MatterMost 연동        | 모집글 작성자·교육생에게 연락 DM 전달                                                                                                            |
| M11 | 데이터     | 외부 공모전·행사 수집  | 외부 개발 관련 공모전 및 행사 정보 주기적 수집                                                                                              |
| M12 | 데이터     | 데이터 가공            | 개발 관련 활동 분류, 정보 추출 및 요약                                                                                                      |
| M13 | 데이터     | GitHub API 연동        | 교육생의 공개 개발 활동 데이터 주기적 수집 및 갱신                                                                                          |
| M14 | 탐색       | 외부 공모전·행사 탐색  | 수집된 개발 활동 정보 조회 및 검색                                                                                                          |
| M15 | 모집       | 외부 활동 기반 팀 모집 | 공모전 및 행사 정보를 활용한 모집글 등록                                                                                                    |
| M16 | AI | RAG 기반 팀원 추천 | 모집 조건(직무, 기술)으로 교육생을 추천하고 근거를 함께 제공. 검색 벡터는 소개와 프로젝트로 만들고, GitHub는 보유 기술 보강과 추천 근거에 사용. 화면에서는 안내원 Agent를 통해 이용 |
| M17 | AI | 자연어 기반 탐색 Agent | 자연어 요청을 해석해 교육생 검색, 팀원 추천, 공모전 검색 도구를 호출. **일부:** 팀(모집글) 검색 도구는 없음 |
| M18 | 데이터 | 실시간 데이터 처리 | **일부:** 위치와 채팅을 실시간으로 저장. 실시간 가공과 활동 로그 기록은 미구현 |
| M19 | 데이터 | 정기 데이터 집계 | **미구현:** 일별 기술·모집 통계 테이블만 있음 |
| M20 | 데이터 | 데이터 저장 및 검색 | PostgreSQL에 원본·가공 데이터를 저장하고 Elasticsearch에 색인. 별도 장기 보관은 없음 |
| M21 | 인터페이스 | 일반 웹 모드 | **일부:** 로그인, 가입, 비밀번호 재설정, 공모전 목록·상세만 웹 화면. 나머지는 게임 안에서 제공 |

### Should Have — 중요 기능

서비스의 완성도와 사용자 경험을 높이기 위해 우선적으로 구현할 기능.

| ID  | 분류       | 기능                 | 상세 설명                                       |
| --- | ---------- | -------------------- | ----------------------------------------------- |
| S01 | 인터페이스 | 메타버스 모드        | Phaser 기반 2D 가상 공간 제공                   |
| S02 | 인터페이스 | 모드 전환 | **미구현** |
| S03 | 메타버스   | 캐릭터 생성 및 이동  | 캐릭터를 통한 가상 공간 탐색                    |
| S04 | 메타버스   | 실시간 사용자 동기화 | 다른 교육생의 접속 상태 및 캐릭터 위치 확인     |
| S05 | 메타버스 | 시설 상호작용 | 가상 공간 내 시설을 통한 서비스 기능 이용 (이용 기록은 남기지 않음) |
| S06 | 메타버스   | 사용자 상호작용      | 다른 교육생의 프로필 조회 및 연락          |
| S07 | 메타버스   | 실시간 채팅          | 접속 중인 교육생 간 대화 및 교류                |
| S09 | AI | 개인화된 팀 추천 | **일부:** API만 있고 화면에서 부르지 않음 |
| S10 | AI | 외부 개발 활동 추천 | **일부:** API만 있고 화면에서 부르지 않음. Agent는 공모전 검색만 제공 |
| S11 | 알림 | MatterMost 알림 | 연락을 보내면 DM 전달 |
| S12 | 분석 | 통계 시각화 | **미구현:** 집계 작업, API, 화면이 없음 |

### Could Have — 선택 기능

개발 일정과 여유에 따라 추가적으로 구현할 수 있는 기능.

| ID  | 분류     | 기능                | 상세 설명                                     |
| --- | -------- | ------------------- | --------------------------------------------- |
| C01 | 메타버스 | 캐릭터 커스터마이징 | 캐릭터 외형 및 코스튬 변경                    |
| C02 | 메타버스 | 추가 공간 제공      | 소통 및 팀별 활동 공간 추가                   |
| C03 | 메타버스 | 감정 표현           | 이모티콘 및 캐릭터 동작                       |
| C04 | 탐색     | 즐겨찾기            | 관심 있는 교육생, 모집글, 외부 활동 저장      |
| C05 | 프로필   | 개발 활동 시각화    | GitHub 활동 추이 및 기술 사용 현황 제공       |
| C06 | AI       | 모집글 자동 작성    | 외부 활동 및 모집 조건 기반 모집글 초안 생성  |
| C07 | 알림     | 맞춤형 알림         | 관심 분야에 적합한 신규 모집글 및 공모전 알림 |
| C08 | 매칭     | 팀 구성 이력        | 이전 팀 구성 및 참여 활동 이력 관리           |
| C09 | 메타버스 | 미니맵              | 가상 공간 내 위치 및 시설 확인                |

### Won't Have — 제외 기능

이번 프로젝트의 개발 범위에 포함하지 않는 기능.

| ID  | 분류     | 기능              | 상세 설명                                   |
| --- | -------- | ----------------- | ------------------------------------------- |
| W01 | 메타버스 | 전투 시스템       | 캐릭터 간 전투 및 몬스터 사냥               |
| W02 | 메타버스 | 성장 시스템       | 레벨 및 경험치 시스템                       |
| W03 | 메타버스 | 사용자 간 거래 | 교육생끼리의 재화·아이템 거래 (공부로 얻는 포인트와 상점은 제공) |
| W04 | 소통     | 음성 및 화상 채팅 | 실시간 음성·영상 통신                       |
| W05 | 프로젝트 | 프로젝트 관리     | 일정, 업무 분배, 칸반보드 등의 협업 도구    |
| W06 | 프로젝트 | 소스 코드 관리    | Git 저장소 생성 및 코드 협업 기능           |
| W07 | 플랫폼   | 외부 사용자 가입  | SSAFY 교육생이 아닌 일반 사용자 대상 서비스 |
| W08 | 플랫폼   | 네이티브 앱       | iOS 및 Android 전용 애플리케이션            |

# 데이터 설계

## 데이터 소스 확인

인력싸무소의 데이터는 교육생 간 팀 구성을 지원하기 위해 수집한다. 사용자가 직접 등록하는 프로필,모집글,연락 기록을 서비스의 기준 데이터로 삼고, GitHub 개발 활동과 외부 공모전/행사 정보를 주기적으로 갱신하여 탐색 및 AI 추천에 활용한다. <br />일반 웹 화면과 메타버스는 동일한 서비스 데이터를 공유한다.

### 데이터 소스 목록

| 데이터 소스      | 수집 방식               | 주요 수집 항목                                                                                    | 활용 기능                               | 관련 ID            |
| ---------------- | ----------------------- | ------------------------------------------------------------------------------------------------- | --------------------------------------- | ------------------ |
| 교육생 입력      | 서비스 내부 입력        | 기술 스택, 희망 직무, 프로젝트 경험, 관심 분야, 팀 참여 의사                                      | 프로필, 검색, 추천                      | M02\~M06           |
| GitHub           | REST API, GraphQL API   | 사용자 ID, 공개 저장소 메타데이터, 최근 1년간 일별 기여 횟수(잔디)                                | 프로필 갱신, 개발 활동 시각화, RAG 추천 | M13, M16, C05      |
| 외부 공모전·행사 | 공모아뷰 RSS와 상세 페이지 | 제목, 링크, GUID, 분류, 설명, 게시 시각, 주최, 접수 기간, 참가 대상, 분야, 지역, 활동 기간, 혜택·상금 | 개발 활동 탐색, 모집글 작성 | M11, M12, M14, M15 |
| 팀 모집 및 연락  | 서비스 내부 입력·이벤트 | 모집 조건, 연락 기록(보낸 사람, 받는 사람, 발송 결과)                                             | 팀 구성                                 | M04, M10           |
| 서비스 활동 로그 | 미구현 | 테이블만 있고 기록하지 않음 | (예정) 실시간 가공, 기간별 분석 | M18, M19 |
| MatterMost | Incoming webhook, 슬래시 커맨드 | Mattermost 사용자 ID와 아이디(슬래시 커맨드), DM 발송 결과(웹훅) | 교육생 인증, 연락 전달 | M01, M10 |
| 메타버스         | 실시간 접속 상태        | 사용자 ID, 좌표, 방향, 접속 방 ID                                                                 | 캐릭터 동기화                           | S03, S04           |

### GitHub 데이터 소스 확인

교육생이 등록하고 수집에 동의한 GitHub 공개 계정의 정보를 팀원 탐색 및 AI 추천에 활용한다.

| API                                                                      | 수집 필드                                                                                                                                                                                         | 활용 목적                                              |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| <code>GET /users/{username}</code>                                       | <code>id</code>, <code>login</code>                                                                                                                                                               | GitHub 계정 식별                                       |
| <code>GET /users/{username}/repos</code>                                 | <code>id</code>, <code>name</code>, <code>description</code>, <code>language</code>, <code>topics</code>, <code>html_url</code>, <code>pushed_at</code>, <code>fork</code>, <code>archived</code> | 프로젝트 경험 및 기술 스택 파악, 최근 저장소 활동 확인 |
| <code>POST https://api.github.com/graphql</code> (Contribution Calendar) | <code>totalContributions</code>, <code>weeks.contributionDays.date</code>, <code>weeks.contributionDays.contributionCount</code>                                                                  | 최근 1년간 일별 기여 횟수(잔디) 및 활동 추이 확인      |

[GitHub REST API 공식 문서](https://docs.github.com/en/rest/repos/repos)<br />[GitHub GraphQL API 공식 문서](https://docs.github.com/en/graphql/reference/users)

### GitHub 요청 한도 확인 결과

2026-12-15에 공개 계정(octocat)으로 토큰 없이 직접 호출했다.

| 확인 항목                                | 결과                                                      |
| ---------------------------------------- | --------------------------------------------------------- |
| 비인증 REST(core) 한도                   | 시간당 60회. 호출 2번에 2회 줄어듦                        |
| `GET /users/{username}`                  | 200. 1회 소모                                             |
| `GET /users/{username}/repos`            | 200. 페이지 1번에 1회 소모. 100개 단위라 저장소가 많으면 페이지만큼 소모 |
| 비인증 GraphQL(잔디)                     | 한도 0. 호출하면 403. 토큰이 필요하다                     |
| 검색 API 한도(비인증)                    | 시간당 10회. 쓰지 않는다                                  |

- 계정 1개당 REST 최소 2회와 GraphQL 1회가 든다. 비인증은 한 시간에 계정 30개가 한계이고 잔디는 아예 못 받는다. 개인 PAT가 필수다(D93).
- 아직 확인하지 못한 것: PAT로 인증했을 때의 한도, GraphQL 호출 한 번의 점수 소모, 필요한 토큰 권한. 공식 문서는 REST 시간당 5000회, GraphQL 시간당 5000점이라고 안내하지만 직접 확인하지 못했다. `.env`에 `GITHUB_TOKEN`이 없었다.
- 한도를 다 쓰면 남은 계정은 다음 주기로 넘긴다(D94). 처리 규칙은 [FAILURE.md](docs/FAILURE.md)에 있다.

### 외부 공모전·행사 데이터 소스 확인

| 확인 항목   | 결과                                                                                             |
| ----------- | ------------------------------------------------------------------------------------------------ |
| 후보 수집처 | 공모아뷰 RSS(후보), 이용 조건이 명시된 주최기관 API/RSS                                          |
| 접근 방법   | 교육생이 직접 curl로 요청하여 RSS XML 응답을 확인함                                              |
| 제공 범위   | 기존 안내상 최신 100건의 공고·소식 혼합 피드. 제공된 발췌본에서는 공모 인사이트 게시글 13건 확인 |
| 확인된 필드 | title, link, guid, category, description, pubDate                                                |

위는 기획 당시의 확인 결과다. 현재는 RSS를 수집한 뒤 공모아뷰 상세 페이지에서 참가 대상, 분야, 지역, 활동 기간, 혜택·상금을 더 가져온다.

### 공모아뷰 RSS 샘플 확인 결과

실제 응답 예시(제공된 item 중 1건):

```xml
<item>
  <title>뉴스 데이터로 처음 해 볼 일은 질문 고르기예요</title>
  <link>https://www.gongmoaview.com/board/insight/76</link>
  <guid isPermaLink="true">https://www.gongmoaview.com/board/insight/76</guid>
  <category>공모 인사이트</category>
  <description>미디어 데이터 실습과 뉴스빅데이터 해커톤의 작업 범위 한국언론진흥재단은 12월 3일 온라인 실습에서 참가자가 생성형 AI로 분석 코드를 작성해 재단의 미디어 조사 원시자료를 그래프로 표현해 보도록 프로그램을 짰어요. 뉴스 속 주장을 확인하는 데 관심이…</description>
  <pubDate>Fri, 4 Dec 2026 15:08:40 +0900</pubDate>
</item>
```

| XML 필드    | 저장 필드           | 자료형      | 의미 및 처리 기준                                                 |
| ----------- | ------------------- | ----------- | ----------------------------------------------------------------- |
| title       | source_title        | TEXT        | 원본 제목                                                         |
| link        | source_url          | TEXT        | 공모아뷰 게시글 URL. 주최기관의 공식 공고 URL과 구분              |
| guid        | external_key        | TEXT        | 원본 항목 식별자. 공급자 ID와 함께 중복 판단                      |
| category    | source_category     | VARCHAR     | 공급자 원본 분류                                                  |
| description | source_description  | TEXT        | 원본 설명 또는 발췌문. 말줄임이 포함되어 전체 본문이 아닐 수 있음 |
| pubDate     | source_published_at | TIMESTAMPTZ | 게시 시각. 접수 시작일·마감일과 구분                              |

## 저장 구조

### ERD

PostgreSQL 테이블의 관계를 영역별로 나눠 그렸다. 그림에는 PK, FK, 유니크 컬럼만 적었다.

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

검색과 벡터 추천을 맡는다. 인덱스는 `students`, `recruitment_posts`, `contests` 세 개이고, 대상 1건이 문서 1개와 벡터 1개다. 한국어는 nori(`decompound_mode: none`)로 나눈다. 필드와 매핑을 바꾸는 절차는 [docs/SEARCH.md](docs/SEARCH.md)에 있다.

### PostgreSQL

서비스의 기준 데이터를 저장한다. 테이블은 서비스 원본, 외부에서 받은 원본(raw), 가공 데이터로 나눈다.

| 구분 | 테이블 | 저장 내용 |
| --- | --- | --- |
| 계정·프로필·기술 | `users`, `refresh_tokens`, `mattermost_verifications`, `profiles`, `profile_projects`, `technologies`, `technology_aliases`, `profile_technologies` | 계정, 소속, 희망 직무, 관심 분야, 프로젝트, 기술 |
| 모집·연락 | `recruitment_posts`, `recruitment_post_technologies`, `notification_logs` | 모집글, Mattermost 발송 기록 |
| 메타버스 | `characters`, `character_positions`, `chat_messages`, `study_sessions`, `point_transactions`, `drink_orders` | 아바타, 위치, 채팅, 공부 시간, 포인트, 음료 주문 |
| 추천·Agent | `recommendation_requests`, `recommendation_items`, `agent_conversations`, `agent_messages` | 추천 요청과 근거, 대화 |
| 활동 로그·집계 | `search_events`, `profile_view_events`, `post_view_events`, `contest_view_events`, `mode_switch_events`, `facility_interaction_events`, `daily_technology_stats`, `daily_recruitment_stats` | 테이블만 있고 아직 기록·집계하지 않음 |
| 외부 원본 | `collection_runs`, `contest_raw_items`, `github_raw_items` | 수집 실행 기록, 받은 원본(JSONB) |
| GitHub 연동 | `github_accounts`, `github_authorizations` | 연동 계정, 저장 대기 중인 인증 |
| 가공 | `contests`, `contest_technologies`, `github_repositories`, `github_daily_contributions`, `github_repository_technologies` | 공모전 정보, GitHub 저장소와 잔디 |

원본은 재수집하면 최신값으로 덮어쓰므로 날짜별 이전 원본은 남기지 않는다(D12). 지우는 데이터는 행을 남기고 삭제 표시를 한다. 컬럼과 제약은 [docs/ERD.md](docs/ERD.md)에 있다.

### 데이터 결측 및 실패 시 처리

없는 값은 `null`로 두고 채워 넣지 않는다. 항목 하나가 실패해도 나머지는 저장하고 실패 수를 센다. 상세는 [docs/FAILURE.md](docs/FAILURE.md)에 있다.

# 데이터 처리와 서비스 구성

## 처리 방식

데이터 기술은 Airflow, Elasticsearch, PostgreSQL을 사용한다. Kafka, Flink, Spark, Hadoop, Kibana는 사용하지 않는다.

수집, 정제, 임베딩, 색인은 Airflow가 주기 배치로 한다. 일별 통계 집계는 아직 구현하지 않았다. 위치와 채팅 같은 실시간 데이터는 Colyseus가 Django 내부 API로 보내 저장한다. 자세한 구성은 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 있다.

## 저장소 역할

PostgreSQL은 원본과 이력을 둔다(통계 테이블은 아직 비어 있다). Elasticsearch는 검색용 복사본과 임베딩 벡터를 둔다. 벡터는 Elasticsearch에만 있다. [표](docs/ARCHITECTURE.md#저장소-역할)

## 실패 처리

모든 수집 실행은 `collection_runs`에 남기고, 실패해도 이미 저장된 데이터는 지우지 않는다. 알림은 Airflow 화면만 쓴다. [docs/FAILURE.md](docs/FAILURE.md)

## 구성도

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 실행 구성과 배포 구성 그림이 있다. 화면 구성은 [docs/WIREFRAMES.md](docs/WIREFRAMES.md)에 있다.

# API 명세

[docs/API.md](docs/API.md)

## REST 규칙

| 항목 | 규칙 |
| --- | --- |
| 주소 | 화면용은 `/api/v1`, 내부용은 `/internal/v1`. 내부용은 밖에 열지 않는다 |
| 메서드 | 조회 `GET`, 생성 `POST`, 수정 `PUT`·`PATCH`, 삭제 `DELETE` |
| 형식 | JSON, 필드 이름 `snake_case`, ID는 UUID, 시각은 시간대를 포함한 ISO 8601. Agent 메시지 응답만 스트리밍 |
| 응답 봉투 | 모든 JSON 응답은 `data`, `error`, `meta`를 가진다 |
| 상태 코드 | 200, 201, 400, 401, 403, 404, 409, 429, 503 |
| 결과 없음 | 목록은 `200`과 빈 배열, 단건은 `404` |
| 인증 | `HttpOnly` 쿠키의 JWT(5분)와 재발급 토큰(14일). 변경 요청에는 `X-CSRFToken` 헤더 |
| 페이지 나누기 | 검색·관리 목록은 `page`·`size`, 채팅 기록과 Agent 메시지는 cursor |

## 응답 예시

명세에 있는 예시이며 실제 응답을 떠 온 것은 아니다. 다른 API의 예시는 [docs/API.md](docs/API.md)에 있다.

교육생 탐색 `GET /api/v1/students`

```json
{"data": {"items": [{"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}]}, "error": null, "meta": {"page": 1, "size": 20, "total": 1}}
```

팀원 추천 `POST /api/v1/recommendations`

```json
{"kind": "TEAMMATE", "conditions": {"roles": ["백엔드"], "technology_ids": ["1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b"]}, "include_similar": false, "size": 5}
```

```json
{"data": {"id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e", "kind": "TEAMMATE", "items": [{"rank": 1, "match_type": "EXACT", "score": 0.87, "reason": "Django 저장소를 최근까지 운영했고 팀을 구하는 중입니다.", "evidence": [{"source_type": "GITHUB_REPOSITORY", "source_id": "f0e1d2c3-b4a5-4968-8776-655443322110", "excerpt": "books: 도서 추천"}], "student": {"user_id": "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f", "nickname": "api_kim", "participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 2, "desired_roles": ["백엔드"], "interest_domains": ["교육", "데이터"], "technologies": [{"id": "1d9e8f7a-6b5c-4d3e-9a1b-2c3d4e5f6a7b", "name": "Django"}]}}], "created_at": "2026-12-15T16:30:00+09:00"}, "error": null, "meta": {}}
```

모집글 작성자에게 연락 `POST /api/v1/recruitment-posts/{post_id}/contacts`

```json
{"data": {"notification_status": "SENT"}, "error": null, "meta": {}}
```

오류

```json
{"data": null, "error": {"code": "AI_UNAVAILABLE", "message": "추천을 잠시 사용할 수 없습니다."}, "meta": {}}
```

## API별 조회 데이터

| 화면 기능 | API | 읽고 쓰는 데이터 | 값을 만드는 작업 | 결과 없음·오류 |
| --- | --- | --- | --- | --- |
| 프로필 | `GET`·`PUT`·`PATCH /me/profile` | PG `profiles`, `profile_projects`, `profile_technologies` | 사용자 입력, GitHub 수집 | 400 |
| 교육생 탐색 | `GET /students` | PG `users`, `profiles`, `profile_technologies` | 저장 즉시 반영 | 빈 목록, 400 |
| 교육생 상세 | `GET /students/{user_id}` | PG 프로필 테이블, `github_accounts`, `github_repositories`, `github_daily_contributions` | `github_collection` (매일 03:00, 연동 직후) | 404 |
| 모집글 | `/recruitment-posts` | PG `recruitment_posts`, `recruitment_post_technologies` | 사용자 입력 | 빈 목록, 400, 404 |
| 연락 | `POST …/contacts` | PG `notification_logs`, Mattermost 웹훅 | 요청 안에서 바로 발송 | 404, 409, 503 |
| 공모전 | `GET /contests`, `GET /contests/{contest_id}` | PG `contests`, `contest_technologies` | `contest_rss_collection` (6시간마다) | 빈 목록, 404 |
| 팀원·팀·공모전 추천 | `POST /recommendations` | ES `students`, `recruitment_posts`, `contests`, PG `recommendation_requests`, `recommendation_items`, AI API | 색인 동기화 DAG 3개 (1분마다) | 빈 목록, 404, 503 |
| Agent 대화 | `/agent/conversations` | PG `agent_conversations`, `agent_messages`, ES, AI API | 위와 같음 | 404, 503 |
| 캐릭터·채팅 | `/me/character`, `/chat-messages` | PG `characters`, `character_positions`, `chat_messages` | 실시간 서버가 내부 API로 저장 | 404 |

화면의 게시판 목록은 모두 PostgreSQL에서 읽고, Elasticsearch는 추천과 Agent만 읽는다. 추천 API 가운데 화면에서 쓰는 것은 Agent를 통한 팀원 추천이다.

# 구현 계획과 결정 기록

## 일정 파악

12/11 ~ 14에 기획을 정리하고 12/15에 구현을 시작했다. 아래는 커밋 기록을 기준으로 정리한 구현 과정이다.

| 날짜 | 구현한 기능 | 구현 방식 |
| --- | --- | --- |
| 12/15 | 기반 구성, 회원 | ERD·API 명세·서비스 간 계약 스키마를 먼저 정하고 Docker Compose로 실행 환경을 만들었다. 회원가입·로그인·비밀번호 재설정 API와 화면을 구현했다 |
| 12/15 | 공모전 수집·가공 | 공모아뷰 RSS를 Airflow로 수집해 원본을 저장한 뒤 정제하고, LLM으로 분류해 Elasticsearch에 색인했다. 목록·상세 API를 만들었다 |
| 12/16 ~ 17 | 온보딩, 메타버스 홈 | 단계형 NPC 온보딩을 만들고, 홈 화면을 Phaser 길드 홀로 바꿨다. 상점·옷차림·공부 시간 API를 추가했다 |
| 12/17 | 프로필, 탐색, 모집, GitHub | 프로필·교육생 탐색·모집글 API를 만들고 검색 색인을 동기화했다. GitHub 저장소와 잔디를 수집했다 |
| 12/17 ~ 19 | 공모전 상세 확장 | 공고 상세 페이지에서 참가 대상, 활동 기간 등을 추가로 수집하고 LLM으로 요약했다. 임베딩을 생성했다 |
| 12/18 | 게임 게시판, 연락 | 게임 안 게시판을 실제 API에 연결했다. 참여 요청·합류 제안을 Mattermost 연락으로 바꿨다. 안내원 챗봇 창과 열람실 공부 좌석을 만들었다 |
| 12/19 | 게임 안 온보딩, 실시간 | 온보딩을 게임 씬으로 옮기고 열람실·카페 맵을 추가했다. Colyseus 서버가 이동·채팅을 동기화하고 Django 내부 API로 저장하게 했다 |
| 12/19 | RAG 추천, Agent | 교육생·모집글 임베딩 검색으로 조건이 정확히 일치하는 대상부터 찾고 근거를 함께 반환한다. Agent는 팀원·공모전·교육생 찾기 도구를 호출해 답한다 |
| 12/20 | 인증 강화, 화면 | GitHub 연동을 OAuth 본인 확인으로, 가입 인증을 Mattermost 슬래시 커맨드로 바꿨다. 메인 화면, 채널 선택, 탈것을 추가했다. 기술 별칭으로 표기 차이를 맞췄다 |
| 12/20 ~ 21 | 게시판 조회 | 색인 배치가 늦어도 새 글이 보이도록 교육생·모집글·공모전 목록을 PostgreSQL에서 읽게 바꿨다 |
| 12/21 | 데이터 품질, 배포 | 개발 공모전 분류 프롬프트를 보강하고, 다른 주소로 다시 올라온 공고의 중복 저장을 막았다. GitHub에서 GitLab으로 미러링을 추가했다 |

## 작업 순서

앞 단계의 결과가 있어야 다음 단계를 확인할 수 있다. 첫 확인 흐름은 공모전 1건이 RSS 수집 → 가공 → 저장 → 화면까지 같은 ID로 이어지는 것이다.

| 순서 | 작업 | 담당 | 완료 기준 | 상태 |
| --- | --- | --- | --- | --- |
| 1 | ERD, API 계약, 실행 환경 | 이호섭 | 명령 한 번으로 전체 서비스가 뜬다 | 완료 |
| 2 | 회원가입·로그인, 프로필, 참여 상태 | 이호섭 | 가입한 교육생이 프로필과 참여 의사를 등록·수정한다 | 완료 |
| 3 | 공모전 수집·가공·탐색 | 정소향 | 수집한 공고가 개발 관련 여부, 요약과 함께 목록·상세에 보인다 | 완료 |
| 4 | 모집글, 교육생 탐색, 연락 | 이호섭 | 조건으로 찾은 상대에게 Mattermost DM이 간다 | 완료 |
| 5 | GitHub 연동, 저장·검색 색인 | 이호섭 | 본인 계정의 저장소와 잔디가 프로필에 보인다 | 완료 |
| 6 | RAG 추천, Agent | 정소향 | 추천 결과마다 근거가 함께 나온다 | 완료 |
| 7 | 메타버스, 실시간 동기화·채팅 | 이호섭 | 같은 채널의 두 사용자가 서로의 이동과 채팅을 본다 | 완료 |
## 변경 기록

전체 결정과 이유는 [docs/DECISIONS.md](docs/DECISIONS.md)에 있다. 아래는 화면, API, 데이터에 영향을 준 주요 변경이다.

| 결정일 | 바뀐 내용 | 근거 | 영향 |
| --- | --- | --- | --- |
| 12/15 | Mattermost 발송을 봇에서 incoming webhook으로 변경 (D96) | 봇 승인을 기다리지 않는다 | 보내기만 가능 |
| 12/18 | 참여 요청·합류 제안을 없애고 Mattermost 연락으로 대체 (D196) | 연락과 팀 구성 논의를 Mattermost에서 한다 | M07~M09 제거, 연락 API 추가, 관련 테이블 삭제 |
| 12/19 | 온보딩을 웹 화면에서 게임 안으로 이동 | 가입 직후부터 메타버스에서 진행한다 | 웹 온보딩 화면 제거, 아바타 생성 단계 추가 |
| 12/20 | GitHub 연동을 OAuth 본인 확인으로 변경 (D450, D451) | 본인이 로그인할 수 있는 계정만 연결한다 | 아이디 입력 방식 제거, `github_authorizations` 추가 |
| 12/20 | 가입·비밀번호 재설정 인증을 슬래시 커맨드로 변경 (D461) | 아이디를 잘못 입력하면 남에게 인증 코드가 갔다 | 인증 API와 화면 변경 |
| 12/20 ~ 21 | 게시판 목록을 PostgreSQL에서 읽도록 변경 (D419, D464) | 색인 배치가 멈춰도 새 글이 보인다 | 교육생·모집글·공모전 목록 |
