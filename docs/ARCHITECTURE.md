# 시스템 구성도

## 실행 구성

브라우저는 Nginx 하나만 만난다. 나머지는 모두 Nginx 뒤에 있다.

```mermaid
flowchart LR
  Browser["브라우저"]
  Nginx["Nginx"]

  subgraph app["서비스"]
    Client["client<br/>Vue, Phaser"]
    Api["api<br/>Django"]
    Realtime["realtime<br/>Colyseus"]
    Airflow["airflow<br/>수집, 색인"]
  end

  subgraph store["저장소"]
    PG[("PostgreSQL<br/>원본, 이력")]
    ES[("Elasticsearch<br/>검색, 벡터")]
    Log[("활동 로그 파일<br/>공유 볼륨")]
  end

  subgraph ext["바깥"]
    MM["Mattermost 웹훅"]
    AI["AI API"]
    GH["GitHub API"]
    RSS["공모전 RSS"]
  end

  Browser --> Nginx
  Nginx -->|"/"| Client
  Nginx -->|"/api, /admin, /static"| Api
  Nginx -->|"/realtime, 웹소켓"| Realtime

  Realtime -->|"/internal/v1"| Api
  Api --> PG
  Api -->|"검색 조회"| ES
  Api -->|"DAG 실행 요청"| Airflow
  Api -->|"한 줄씩 적기"| Log
  Api --> MM
  Api --> AI

  Airflow -->|"직접 쓰기"| PG
  Airflow -->|"색인"| ES
  Airflow -->|"30분마다 옮기고 지움"| Log
  Airflow --> GH
  Airflow --> RSS
  Airflow --> AI
```

- `/internal`은 Nginx가 막는다. 실시간 서버가 컨테이너 안에서 api를 직접 부른다.
- 실시간 서버는 DB에 쓰지 않는다. 위치와 채팅은 Django 내부 API가 저장한다.
- 파이프라인은 내부 API를 거치지 않고 PostgreSQL에 직접 쓴다([API.md](API.md)).
- Django는 Elasticsearch를 읽기만 한다. 쓰는 쪽은 Airflow 배치뿐이다.
- Mattermost는 웹훅으로 보내기만 한다. 사용자 조회는 못 한다.

## 배포 구성

서버는 Oracle Cloud 오사카 리전의 AMD(x86_64) 서버다(D474). 절차는 [DEPLOY.md](DEPLOY.md)에 있다.

```mermaid
flowchart LR
  Dev["개발자"]
  GitHub["GitHub<br/>원본, Actions"]
  GitLab["SSAFY GitLab<br/>미러"]
  Hub["GHCR<br/>이미지 저장소"]
  LE["Let's Encrypt"]
  Storage["OCI Object Storage<br/>DB 백업"]

  subgraph server["Oracle 서버"]
    Runner["self-hosted 러너"]
    Nginx["Nginx<br/>80, 443"]
    Certbot["certbot<br/>12시간마다 갱신"]
    Stack["api, realtime, airflow<br/>elasticsearch, postgres"]
    Monitor["grafana, prometheus, loki<br/>수집기 4개"]
  end

  Admin["팀원"]
  Telegram["텔레그램<br/>운영자 알림"]
  Uptime["UptimeRobot<br/>5분마다 사이트 확인"]

  Dev -->|"PR"| GitHub
  GitHub -->|"Actions 미러링"| GitLab
  GitHub -->|"x86_64 빌드 후 push<br/>태그 = 서비스-커밋"| Hub
  Runner -->|"배포 작업을 받아 감"| GitHub
  Runner -->|"deploy.sh"| Stack
  server -->|"이미지 pull"| Hub
  Stack -->|"6시간마다 pg_dump"| Storage
  Certbot --> LE
  Certbot --> Nginx
  Nginx --> Stack
  Admin -->|"SSH 터널<br/>ES, Airflow 화면"| Stack
  Admin -->|"SSH 터널<br/>모니터링 화면"| Monitor
  Monitor -->|"5초마다 수집<br/>활동 로그와 오류 기록 읽기"| Stack
  Monitor -->|"응답 시간 로그"| Nginx
  Monitor -->|"멈춤, 오류율, 디스크"| Telegram
  Stack -->|"예약 작업 실패"| Telegram
  Uptime --> Nginx
```

- 밖으로 여는 포트는 Nginx의 80, 443뿐이다. PostgreSQL, Elasticsearch, Airflow, 그라파나는 서버 안에서만 열고 팀원은 SSH 터널로 들어간다.
- GitHub에서 `dev → main` PR을 merge하면 자동 배포한다(D470).
- 이전 버전으로 돌릴 때는 이미지 태그를 되돌린다.

## 저장소 역할

| 저장소 | 두는 것 | 두지 않는 것 |
|---|---|---|
| PostgreSQL | 원본, 이력. 삭제는 soft delete. 통계 테이블은 아직 비어 있다 | 임베딩 벡터 |
| Elasticsearch | 검색용 복사본, 임베딩 벡터 | 원본. 지워져도 PG에서 다시 만든다. 벡터만 예외라 [SEARCH.md](SEARCH.md)의 절차를 따라야 한다 |
| 실시간 서버 메모리 | 룸 상태(접속자 위치 등) | 저장할 것. 위치는 10초마다 api로 보낸다(D31, D35) |
| 프로필 사진 파일(볼륨 `profile-photos`) | 256×256 WebP. 탈퇴하면 바로 지운다(D578, D584) | 원본 사진. DB 백업에 들지 않는다 |
| 오류 기록 파일(볼륨 `error-log`) | 로키로 보내기 전의 오류. 마지막으로 적힌 뒤 7일이 지나면 지운다(D547) | 활동 기록 |
| 활동 로그 파일(볼륨 `activity-log`) | 아직 PG로 옮기지 않은 행동 기록. 최대 30분쯤 머문다(D512) | 옮긴 기록. 원본을 남기지 않는다 |
| 브라우저 쿠키 | 인증 토큰 두 개(HttpOnly, D33) | |

벡터는 ES에만 있다. ES 볼륨을 잃으면 임베딩을 모두 다시 만들어야 한다.

## 서비스별 책임

| 서비스 | 책임 | 하지 않는 것 |
|---|---|---|
| client | 화면, 게임 렌더링 | 데이터 저장 |
| api | REST API, 인증, 영속 데이터, AI와 추천 | 실시간 상태 |
| realtime | 서버 권위 게임 상태, 이동·채널 | DB 쓰기 |
| airflow | 수집, 정제, 임베딩, 색인, 활동 로그 적재 (집계는 미구현) | 사용자 요청 처리 |
| shared | 서비스 사이 계약(JSON Schema) | 로직 |
