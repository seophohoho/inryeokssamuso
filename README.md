<h1 align="center">
  <img src="arts/title_logo/out/title_logo_4x.png" alt="인력싸무소" width="324">
</h1>

<p align="center">
  <a href="https://inryeokssamuso.com"><img src="https://img.shields.io/website?url=https%3A%2F%2Finryeokssamuso.com%2Fapi%2Fv1%2Fhealth&amp;label=%EC%A0%91%EC%86%8D%ED%95%98%EA%B8%B0&amp;up_message=online&amp;down_message=offline" alt="접속하기"></a>
  <a href="https://github.com/seophohoho/inryeokssamuso/releases/latest"><img src="https://img.shields.io/github/v/release/seophohoho/inryeokssamuso?label=Release" alt="Release"></a>
  <a href="https://github.com/seophohoho/inryeokssamuso/actions/workflows/deploy.yml"><img src="https://img.shields.io/github/actions/workflow/status/seophohoho/inryeokssamuso/deploy.yml?branch=main&amp;label=Deploy" alt="Deploy"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Vue-4FC08D?logo=vuedotjs&amp;logoColor=white" alt="Vue">
  <img src="https://img.shields.io/badge/Phaser-8B3FD9" alt="Phaser">
  <img src="https://img.shields.io/badge/Colyseus-7B3FE4" alt="Colyseus">
  <img src="https://img.shields.io/badge/Django-092E20?logo=django&amp;logoColor=white" alt="Django">
  <img src="https://img.shields.io/badge/Airflow-017CEE?logo=apacheairflow&amp;logoColor=white" alt="Airflow">
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&amp;logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Elasticsearch-005571?logo=elasticsearch&amp;logoColor=white" alt="Elasticsearch">
  <img src="https://img.shields.io/badge/Grafana-F46800?logo=grafana&amp;logoColor=white" alt="Grafana">
</p>

<table>
  <tr>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_lobby.png" alt="로비에서 캐릭터가 이동하며 채팅하는 화면"><br>로비</td>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_reading.png" alt="교육생들이 앉아 공부하는 열람실 화면"><br>열람실</td>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_study_cafe.png" alt="교육생들이 앉아 공부하는 카페 화면"><br>카페</td>
    <td align="center" width="25%"><img src="docs/screenshots/vehicle.png" alt="로비에서 자동차를 타고 다니는 화면"><br>탈것</td>
  </tr>
  <tr>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_recruit.png" alt="팀원 모집글을 조회하는 게시판 화면"><br>팀원 모집 게시판</td>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_board.png" alt="조건으로 교육생을 찾는 게시판 화면"><br>교육생 목록 게시판</td>
    <td align="center" width="25%"><img src="docs/screenshots/contests.png" alt="접수 중인 공모전과 해커톤을 찾는 게시판 화면"><br>공모전 게시판</td>
    <td align="center" width="25%"><img src="src/client/public/landing/shot_reception_chat.png" alt="안내원이 마감이 가까운 공모전을 답하는 화면"><br>안내원 AI Agent</td>
  </tr>
  <tr>
    <td align="center" width="25%"><img src="docs/screenshots/avatar.png" alt="피부색, 머리, 옷을 골라 아바타를 만드는 화면"><br>아바타 생성</td>
    <td align="center" width="25%"><img src="docs/screenshots/my_profile.png" alt="내 소개와 소속, 팀 제안 받기를 관리하는 화면"><br>내 프로필</td>
    <td align="center" width="25%"><img src="docs/screenshots/student_profile.png" alt="교육생의 소개, 희망 직무, 사용 기술을 보는 화면"><br>교육생 프로필</td>
    <td align="center" width="25%"><img src="docs/screenshots/settings.png" alt="이동과 메뉴 키를 바꾸는 설정 화면"><br>설정</td>
  </tr>
  <tr>
    <td align="center" width="25%"><img src="docs/screenshots/wardrobe.png" alt="가진 옷과 모자를 아바타에 입혀 보는 옷장 화면"><br>옷장 (코스튬)</td>
    <td align="center" width="25%"><img src="docs/screenshots/shop.png" alt="포인트로 옷과 탈것을 사는 상점 화면"><br>상점</td>
    <td align="center" width="25%"><img src="docs/screenshots/gacha.png" alt="티켓이나 포인트로 상품을 뽑는 뽑기 기계 화면"><br>뽑기</td>
    <td align="center" width="25%"><img src="docs/screenshots/gacha_result.png" alt="10장 뽑기로 나온 상품을 보여 주는 화면"><br>뽑기 결과</td>
  </tr>
</table>

# 서비스 개요

## 서비스 소개

인력싸무소는 SSAFY 교육생을 대상으로 팀을 찾는 교육생과 팀원을 모집하는 교육생을 연결하는 데이터 기반 팀 매칭 플랫폼이다.

교육생은 자신의 기술 경험과 팀 참여 의사를 알리고, 원하는 조건에 맞는 팀이나 팀원을 탐색할 수 있다. 서비스는 메타버스(게임 화면)에서 이용하며, 다른 교육생과 실시간으로 교류할 수 있다.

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

![사용자 흐름](docs/user_flow.png)

## <b>MoSCoW</b>

### Must Have — 필수 기능

| ID  | 분류       | 기능                 | 핵심 내용                                                                                 |
| --- | ---------- | -------------------- | ----------------------------------------------------------------------------------------- |
| M01 | 회원       | 회원가입·로그인      | SSAFY 교육생 인증                                                                         |
| M02 | 프로필     | 프로필 등록·수정     | 기술, 프로젝트, 관심 분야, 사진                                                           |
| M03 | 프로필     | 팀 참여 상태         | 등록·변경                                                                                 |
| M04 | 모집       | 모집글 관리          | 등록·조회·수정·삭제·마감                                                                  |
| M05 | 탐색       | 팀 탐색              | 모집글 검색·필터                                                                          |
| M06 | 탐색       | 교육생 탐색          | 교육생 검색·필터                                                                          |
| M07 | 연락       | Mattermost 연락·알림 | 상대에게 연락 DM, 보낸 사람에게 확인 DM                                                   |
| M08 | 데이터     | 공모전·행사 수집     | 주기 수집                                                                                 |
| M09 | 데이터     | 데이터 가공          | 분류(규칙·LLM), 추출, 중복 제거, 요약 문장 조합                                           |
| M10 | 데이터     | GitHub API 연동      | 공개 활동 수집·갱신                                                                       |
| M11 | 탐색       | 공모전·행사 탐색     | 조회·검색                                                                                 |
| M12 | 모집       | 외부 활동 기반 모집  | 공모전이나 대회 주소로 모집글 등록                                                        |
| M13 | AI         | RAG 팀원 추천        | 직무·기술 조건 + 근거. 벡터는 소개·프로젝트, GitHub는 기술 보강·근거. 안내원 Agent로 이용 |
| M14 | AI         | 자연어 탐색 Agent    | 교육생 검색, 팀원 추천, 공모전 검색·추천                                                  |
| M15 | 데이터     | 실시간 처리          | 위치·채팅·공부 시간 저장                                                                  |
| M16 | 데이터     | 저장·검색            | PostgreSQL + Elasticsearch. DB는 6시간마다 백업                                           |
| M17 | 인터페이스 | 랜딩 페이지          | 로그인, 가입, 비밀번호 재설정                                                             |
| M18 | 인터페이스 | 메타버스 화면        | Phaser 2D 공간                                                                            |
| M19 | 메타버스   | 캐릭터 생성·이동     | 공간 탐색                                                                                 |
| M20 | 메타버스   | 실시간 동기화        | 접속 상태·위치                                                                            |
| M21 | 메타버스   | 시설 상호작용        | 시설로 서비스 기능 이용                                                                   |

### Should Have — 중요 기능

| ID  | 분류     | 기능            | 핵심 내용                                                                                                              |
| --- | -------- | --------------- | ---------------------------------------------------------------------------------------------------------------------- |
| S05 | 메타버스 | 사용자 상호작용 | **일부:** 다른 사람의 닉네임·공부 시간·말풍선 표시. 캐릭터를 눌러 프로필을 보거나 연락하는 기능은 없고 게시판에서 한다 |
| S06 | 메타버스 | 실시간 채팅     | 접속자 간 대화                                                                                                         |
| S07 | AI       | 개인화 팀 추천  | **일부:** API만 있음, 화면 미연결                                                                                      |
| S08 | AI       | 외부 활동 추천  | 내 프로필 기반 공모전 추천. 안내원 Agent로 이용                                                                        |

### Could Have — 선택 기능

| ID  | 분류     | 기능                | 핵심 내용                              |
| --- | -------- | ------------------- | -------------------------------------- |
| C01 | 메타버스 | 캐릭터 커스터마이징 | 외형·코스튬·탈것·노트북                |
| C02 | 메타버스 | 추가 공간           | 열람실, 카페                           |
| C03 | 프로필   | 개발 활동 시각화    | GitHub 1년 잔디, 저장소별 언어·토픽    |
| C04 | 메타버스 | 공부 모드·포인트    | 의자에 앉아 공부. 1분에 1포인트        |
| C05 | 메타버스 | 상점                | 포인트로 옷·노트북·탈것 구매           |
| C06 | 메타버스 | 뽑기                | 매일 티켓 1장. 티켓이나 60포인트로 1회 |
| C07 | 메타버스 | 온보딩·튜토리얼     | 첫 접속 질문, 조작 안내                |

### Won't Have — 제외 기능

| ID  | 분류     | 기능                                          |
| --- | -------- | --------------------------------------------- |
| W01 | 메타버스 | 전투 시스템                                   |
| W02 | 메타버스 | 레벨·경험치                                   |
| W03 | 메타버스 | 사용자 간 거래 (공부 포인트·상점·뽑기는 제공) |
| W04 | 소통     | 음성·화상 채팅                                |
| W05 | 프로젝트 | 일정·업무 관리 도구                           |
| W06 | 프로젝트 | 소스 코드 관리                                |
| W07 | 플랫폼   | 외부 사용자 가입                              |
| W08 | 플랫폼   | 네이티브 앱                                   |

# 데이터 설계

## 데이터 소스 확인

![데이터 소스 확인](docs/data_flow.png)

### 데이터 소스 목록

| 데이터 소스      | 수집 방식                                  | 주요 수집 항목                                       | 활용                 | 관련 ID            |
| ---------------- | ------------------------------------------ | ---------------------------------------------------- | -------------------- | ------------------ |
| 교육생 입력      | 서비스 입력                                | 기술, 희망 직무, 프로젝트, 관심 분야, 참여 의사      | 프로필, 검색, 추천   | M02\~M06           |
| GitHub           | REST, GraphQL                              | 사용자 ID, 공개 저장소, 1년 잔디                     | 프로필, 시각화, 추천 | M10, M13, C03      |
| 외부 공모전·행사 | RSS, 상세 페이지                           | 제목, 링크, 분류, 설명, 주최, 기간, 대상, 지역, 혜택 | 탐색, 모집글         | M08, M09, M11, M12 |
| 팀 모집·연락     | 서비스 입력·이벤트                         | 모집 조건, 연락 기록                                 | 팀 구성              | M04, M07           |
| Mattermost       | 웹훅, 슬래시 커맨드                        | 사용자 ID·아이디, 발송 결과                          | 인증, 연락           | M01, M07           |
| 메타버스         | 실시간 접속                                | ID, 좌표, 방향, 방, 채팅, 공부 시간                  | 동기화, 저장         | M15, M19, M20, S06 |
| 활동 로그        | API가 파일에 기록, Airflow가 30분마다 적재 | 로그인, 조회, 검색어                                 | 운영 통계            |                    |

### 데이터 소스 샘플 확인

| 확인 항목   | GitHub                                 | 공모아뷰                            |
| ----------- | -------------------------------------- | ----------------------------------- |
| 접근 방법   | REST(저장소), GraphQL(잔디). 토큰 필요 | RSS, 상세 페이지. 인증 없음         |
| 호출 제한   | 시간당 5,000회                         | 미확인. 상세는 3초 간격, 10건씩     |
| 갱신 주기   | 매일 03:00                             | 6시간마다                           |
| 데이터 양   | 계정당 공개 저장소 전체, 1년 잔디      | 최신 100건                          |
| 빈 값       | 설명, 언어, push 시각                  | 상세 항목 전부                      |
| 식별자      | 저장소 `id`, 잔디는 계정+날짜          | `guid`                              |
| 시각        | UTC                                    | 한국 시간. 게시일이며 접수일이 아님 |
| 이용 조건   | 본인이 인증한 계정의 공개 정보만       | 미확인                              |
| 지난 데이터 | 첫 수집 때 1년 치 적재                 | 피드에서 빠져도 보관                |

<details>
<summary>실제 응답 샘플 (2026-12-21)</summary>

```json
{
  "id": 18221276,
  "name": "git-consortium",
  "language": null,
  "topics": [],
  "pushed_at": "2024-07-12T15:04:33Z",
  "fork": false
}
```

```xml
<item>
  <title>2027년 혜안재단 제2기 미래장학생 모집</title>
  <category>공모전</category>
  <description>주최 재단법인 혜안재단 · 접수 2026.12.14 ~ 2027.01.20 · 상금 상금(총상금 : 400만원)</description>
  <pubDate>Mon, 21 Dec 2026 16:40:00 +0900</pubDate>
</item>
```

</details>

## 저장 구조

### ERD

영역별 그림과 컬럼 설명: [docs/ERD.md](docs/ERD.md)

```mermaid
erDiagram
    users ||--o| profiles : "프로필"
    users ||--o{ refresh_tokens : "재발급 토큰"
    profiles ||--o{ profile_projects : "프로젝트 경험"
    profiles ||--o{ profile_technologies : "보유 기술"
    technologies ||--o{ profile_technologies : ""
    technologies ||--o{ technology_aliases : "별칭"
    users ||--o{ recruitment_posts : "작성"
    contests |o--o{ recruitment_posts : "기반 활동"
    recruitment_posts ||--o{ recruitment_post_technologies : "필요 기술"
    technologies ||--o{ recruitment_post_technologies : ""
    users ||--o{ notification_logs : "수신"
    users |o--o{ notification_logs : "발신"
    recruitment_posts |o--o{ notification_logs : ""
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
    users ||--o{ recommendation_requests : "요청"
    recruitment_posts |o--o{ recommendation_requests : "기준 모집글"
    agent_messages |o--o{ recommendation_requests : "대화에서 요청"
    recommendation_requests ||--o{ recommendation_items : "결과"
    users |o--o{ recommendation_items : "추천 교육생"
    recruitment_posts |o--o{ recommendation_items : "추천 팀"
    contests |o--o{ recommendation_items : "추천 공모전"
    users ||--o{ agent_conversations : "대화"
    agent_conversations ||--o{ agent_messages : "메시지"
    users ||--o{ activity_events : ""
    users ||--o| github_accounts : "연동"
    users ||--o| github_authorizations : "대기 인증"
    github_accounts ||--o{ github_raw_items : "응답"
    collection_runs |o--o{ github_raw_items : ""
    collection_runs |o--o{ contest_raw_items : ""
    github_accounts |o--o{ collection_runs : "수집 대상"
    github_accounts ||--o{ github_repositories : "저장소"
    github_accounts ||--o{ github_daily_contributions : "일별 기여"
    github_repositories ||--o{ github_repository_technologies : "추출 기술"
    technologies ||--o{ github_repository_technologies : ""
    contest_raw_items ||--o| contests : "가공"
    contests ||--o{ contest_technologies : "추출 기술"
    technologies ||--o{ contest_technologies : ""
    technologies ||--o{ daily_technology_stats : ""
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
    activity_events {
        uuid id PK
        uuid user_id FK
    }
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

| 인덱스              | 대상   | 용도            |
| ------------------- | ------ | --------------- |
| `students`          | 교육생 | 검색, 벡터 추천 |
| `recruitment_posts` | 모집글 | 검색, 벡터 추천 |
| `contests`          | 공모전 | 검색, 벡터 추천 |

### PostgreSQL

| 구분             | 테이블                                                                                                                                                            | 저장 내용                                    |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| 계정·프로필·기술 | `users`, `refresh_tokens`, `mattermost_verifications`, `profiles`, `profile_projects`, `technologies`, `technology_aliases`, `profile_technologies`               | 계정, 소속, 직무, 관심 분야, 프로젝트, 기술  |
| 모집·연락        | `recruitment_posts`, `recruitment_post_technologies`, `notification_logs`                                                                                         | 모집글, 발송 기록                            |
| 메타버스         | `characters`, `character_positions`, `chat_messages`, `study_sessions`, `point_transactions`, `drink_orders`, `gacha_ticket_grants`, `gacha_pulls`, `gacha_draws` | 아바타, 위치, 채팅, 공부, 포인트, 음료, 가챠 |
| 추천·Agent       | `recommendation_requests`, `recommendation_items`, `agent_conversations`, `agent_messages`                                                                        | 요청, 근거, 대화                             |
| 외부 원본        | `collection_runs`, `contest_raw_items`, `github_raw_items`                                                                                                        | 실행 기록, 원본(JSONB)                       |
| GitHub 연동      | `github_accounts`, `github_authorizations`                                                                                                                        | 연동 계정, 대기 인증                         |
| 가공             | `contests`, `contest_technologies`, `github_repositories`, `github_daily_contributions`, `github_repository_technologies`                                         | 공모전, 저장소, 잔디                         |
| 활동 로그        | `activity_events`                                                                                                                                                 | 로그인, 조회, 검색 기록                      |
| 일별 집계        | `daily_technology_stats`, `daily_recruitment_stats`                                                                                                               | 아직 비어 있음                               |

### 데이터 결측 및 실패 시 처리

| 상황           | 처리                           |
| -------------- | ------------------------------ |
| 값 없음        | `null` 유지, 채워 넣지 않음    |
| 항목 일부 실패 | 나머지 저장, 실패 수 기록      |
| 재수집         | 원본을 최신값으로 덮어씀 (D12) |
| 삭제           | 행은 남기고 삭제 표시          |
| 활동 로그      | 7일이 지나면 삭제              |

# 데이터 처리와 서비스 구성

## 처리 방식

![처리 방식](docs/data_processing.png)

| 구분 | 기술                               |
| ---- | ---------------------------------- |
| 사용 | Airflow, Elasticsearch, PostgreSQL |

## 저장소 역할

| 저장소             | 두는 것                                | 두지 않는 것 |
| ------------------ | -------------------------------------- | ------------ |
| PostgreSQL         | 원본, 이력                             | 임베딩 벡터  |
| Elasticsearch      | 검색용 복사본, 벡터 (벡터는 여기에만)  | 원본         |
| 실시간 서버 메모리 | 룸 상태                                | 영속 데이터  |
| 파일 볼륨          | 프로필 사진(WebP), 옮기기 전 활동 로그 | 원본 사진    |
| 브라우저 쿠키      | 인증 토큰 2개 (HttpOnly)               |              |

## 실패 처리

| 항목                | 방식                                                      |
| ------------------- | --------------------------------------------------------- |
| 실행 기록           | `collection_runs` (공모전, GitHub 수집)                   |
| 재시도              | DAG마다 2회. GitHub 한도 초과·토큰 거부는 재시도하지 않음 |
| 실패 시 기존 데이터 | 삭제하지 않음                                             |
| 알림                | 텔레그램. 원인은 Grafana 오류 기록에서 확인               |

| 작업        | 실패                      | 처리                                  | 재시도                          |
| ----------- | ------------------------- | ------------------------------------- | ------------------------------- |
| 공모전 수집 | 피드 수신 실패, 저장 0건  | 실행 `FAILED`                         | 5분 간격 2회                    |
|             | 공고 1건 저장·가공 실패   | 그 공고만 제외                        | 다음 수집                       |
|             | AI 분류 실패              | 미분류로 저장                         | 다음 수집                       |
|             | 상세 페이지 실패          | 요약 없이 저장                        | 다음 수집                       |
| GitHub 수집 | 토큰 거부, 호출 한도 초과 | 전체 중단                             | 다음 수집, 밀린 계정부터        |
|             | 계정 없음, 권한 없음      | 그 계정만 `FAILED`                    | 다음 수집                       |
|             | 5xx, 연결 끊김            | 그 계정만 `FAILED`, 5개 연속이면 중단 | 5분 간격 2회, 저장 못 한 계정만 |
|             | 저장소 1건 값 오류        | 그 저장소만 제외                      | 다음 수집                       |
| 검색 색인   | Elasticsearch 멈춤        | 검색만 `503`, 저장은 정상             | 1분 간격                        |
|             | 일부 문서 실패            | 나머지는 색인                         | 1분 간격                        |
|             | 임베딩 실패               | 벡터 없이 색인                        | 다음 색인 (1분)                 |
| 활동 로그   | DB 저장 실패              | 로그 파일 7일 보관                    | 1분 간격 2회, 이후 30분마다     |
|             | 깨진 줄                   | 그 줄만 제외                          | 없음                            |
| DB 백업     | 업로드 실패               | 이전 백업 유지                        | 5분 간격 2회, 이후 6시간마다    |

## 모니터링

| 항목      | 방식                                                                              |
| --------- | --------------------------------------------------------------------------------- |
| 화면      | Grafana (SSH 터널로만 접속)                                                       |
| 지표      | Prometheus. 접속자, API 응답 속도·오류율, 서버·컨테이너 자원 (5초마다, 30일 보관) |
| 오류 기록 | Loki. API, 게임 서버, 예약 작업 (30일 보관)                                       |
| 활동 통계 | PostgreSQL `activity_events` (최근 7일)                                           |
| 알림      | 텔레그램. 서비스·Airflow 멈춤, 오류율 5% 초과, 디스크 90% 초과                    |

[알림 설정](docs/ALERT_SETUP.md)

## 구성도

![구성도](docs/architecture.png)

[배포](docs/DEPLOY_SCENARIO.md)

# API 명세

[API.md](docs/API.md): [REST 규칙](docs/API.md#rest-규칙) · [API 목록](docs/API.md#1-인증계정-m01) · [조회 데이터](docs/API.md#api별-조회-데이터) · [응답 예시](docs/API.md#응답-예시)

# 구현 계획과 결정 기록

## 일정 파악

![일정](docs/schedule.png)

| 날짜     | 구현                       | 방식                                                                                 |
| -------- | -------------------------- | ------------------------------------------------------------------------------------ |
| 12/15    | 기반, 회원                 | 계약(ERD·API) 우선, Docker Compose, 인증 API·화면                                    |
| 12/15    | 공모전                     | RSS 수집 → 정제 → LLM 분류 → 색인, 목록·상세 API                                     |
| 12/16~17 | 온보딩, 홈                 | NPC 온보딩, Phaser 길드 홀, 상점·옷차림·공부 API                                     |
| 12/17    | 프로필, 탐색, 모집, GitHub | API, 색인 동기화, 저장소·잔디 수집                                                   |
| 12/17~19 | 공모전 상세                | 상세 페이지 수집, 요약 문장 조합, 임베딩                                             |
| 12/18    | 게시판, 연락               | 게임 게시판 API 연결, Mattermost 연락, 안내원 챗봇, 공부 좌석                        |
| 12/19    | 온보딩, 실시간             | 게임 씬 온보딩, 열람실·카페, Colyseus 이동·채팅                                      |
| 12/19    | 추천, Agent                | 임베딩 검색(정확 일치 우선) + 근거, Agent 도구 호출                                  |
| 12/20    | 인증, 화면                 | GitHub OAuth, 슬래시 커맨드 인증, 채널 선택, 탈것, 기술 별칭                         |
| 12/20~21 | 게시판 조회                | 목록을 PostgreSQL에서 읽기                                                           |
| 12/21    | 품질, 배포                 | 분류 프롬프트 보강, 중복 공고 방지, GitLab 미러링, GitHub Actions 자동 배포, DB 백업 |
| 12/22    | 운영                       | 활동 로그, 모니터링 화면, 텔레그램 알림                                              |
| 12/22~23 | 메타버스                   | 첫 접속 튜토리얼, 로비 좌석, 뽑기                                                    |
| 12/22~24 | 안내원                     | 공모전 추천, 이전 대화 복원, 교육생 소개 연출, 범위 밖 질문·위기 표현 처리           |
| 12/23    | 가입, 연락                 | 가입 2단계 분리, 프로필 사진, 확인 DM                                                |
| 12/24    | AI 호출                    | Anthropic·OpenAI 직접 호출                                                           |

## 작업 순서

![작업 순서](docs/work_order.png)

| 순서 | 작업                     | 담당   | 완료 기준                         | 상태 |
| ---- | ------------------------ | ------ | --------------------------------- | ---- |
| 1    | ERD, API 계약, 실행 환경 | 이호섭 | 명령 한 번으로 전체 기동          | 완료 |
| 2    | 회원, 프로필, 참여 상태  | 이호섭 | 프로필·참여 의사 등록·수정        | 완료 |
| 3    | 공모전 수집·가공·탐색    | 정소향 | 개발 여부·요약이 목록·상세에 표시 | 완료 |
| 4    | 모집글, 탐색, 연락       | 이호섭 | 찾은 상대에게 DM 전달             | 완료 |
| 5    | GitHub 연동, 색인        | 이호섭 | 저장소·잔디가 프로필에 표시       | 완료 |
| 6    | RAG 추천, Agent          | 정소향 | 추천마다 근거 표시                | 완료 |
| 7    | 메타버스, 동기화·채팅    | 이호섭 | 같은 채널에서 이동·채팅 공유      | 완료 |

## 변경 기록

[DECISIONS.md](docs/DECISIONS.md)

| 결정일   | 변경                                             | 이유                            | 영향                          |
| -------- | ------------------------------------------------ | ------------------------------- | ----------------------------- |
| 12/15    | 발송: 봇 → incoming webhook (D96)                | 봇 승인 대기 없음               | 보내기만 가능                 |
| 12/18    | 참여 요청·합류 제안 → Mattermost 연락 (D196)     | 논의를 Mattermost에서           | 기능·테이블 삭제, 연락 API    |
| 12/19    | 온보딩: 웹 → 게임 (D277)                         | 가입 직후부터 메타버스          | 아바타 단계 추가              |
| 12/19    | 이동 계산: 서버 → 화면, 서버는 검사만 (D384)     | 캐릭터가 뒤로 끌려감            | 속도·벽 검사 추가             |
| 12/20    | GitHub 연동: OAuth (D450, D451)                  | 본인 계정만 연결                | `github_authorizations` 추가  |
| 12/20    | 인증 코드: 슬래시 커맨드 (D461)                  | 오입력 시 타인에게 발송됨       | 인증 API·화면                 |
| 12/20~21 | 게시판 목록: PostgreSQL (D419, D464)             | 색인이 멈춰도 새 글 표시        | 교육생·모집글·공모전          |
| 12/22    | 실패 알림: Airflow 화면 → 텔레그램 (D537, D553)  | 화면을 보지 않아도 알 수 있음   | 봇 토큰 관리                  |
| 12/23    | 보낸 사람에게도 확인 DM (D568)                   | 보낸 사람의 Mattermost에도 기록 | `receipt_status` 추가         |
| 12/23    | AI 호출: GMS → Anthropic·OpenAI 직접 (D641~D644) | GMS 토큰 다 씀                  | API 키 2개, `.env` 변경       |
| 12/24    | Cloudflare: DNS만 → 프록시 (D667)                | 무료 DDoS 방어·캐시             | 그림 교체 배포 시 캐시 비우기 |

# 라이선스

Copyright (C) 2026 인력싸무소 (seophohoho, sohyang00)

| 대상 | 라이선스 | 조건 |
| --- | --- | --- |
| 코드와 문서 (아래 항목 제외) | [AGPL-3.0](LICENSE) | 배포하거나, 고쳐서 서비스하면 소스를 AGPL-3.0으로 공개 |
| 그림과 소리 (`arts/`, `src/client/public/`, `docs/screenshots/`) | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) | 출처를 밝히고 비영리로만 사용 |
| 날씨 자료 ([Open-Meteo](https://open-meteo.com/)) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 출처를 밝히고 비상업용으로만 사용. 날씨 번호를 일곱 가지로 묶어 표시 |
| Galmuri 폰트 (`src/client/public/game/fonts/`) | [OFL 1.1](src/client/public/game/fonts/LICENSE.txt) | 폰트 라이선스를 따름 |

- `arts/`는 그림과 소리를 만드는 코드까지 폴더 전체가 CC BY-NC 4.0이다.
- GitHub, Mattermost, SSAFY의 이름, 로고, 화면은 각 소유자의 것이며 위 라이선스에 포함되지 않는다.
