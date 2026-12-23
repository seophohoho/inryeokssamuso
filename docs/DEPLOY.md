# 배포

배포 서버는 Oracle Cloud 오사카 리전의 AMD(x86_64) 서버다(D474). 이 문서는 배포 흐름, 서버 준비, 운영 절차를 적는다.

## 흐름

GitHub 공개 저장소(`seophohoho/inryeokssamuso`)가 원본이다. SSAFY GitLab은 `mirror-to-gitlab` 워크플로가 모든 브랜치와 태그를 따라 복사하는 미러(mirror — 자동으로 따라 복사되는 사본)다(D468). CI/CD는 GitHub Actions가 한다(D469).

1. `dev`에 push하거나 `dev`·`main` 대상 PR을 열면 `ci` 워크플로가 검사한다. api 테스트, client 타입 검사, realtime 타입 검사와 테스트, pipeline 테스트다. 같은 브랜치에서 앞선 검사가 돌고 있으면 취소한다.
2. GitHub에서 `dev → main` PR을 merge한다(D470).
3. `deploy` 워크플로가 검사, 버전 계산과 이미지 5개 빌드, GHCR에 올리기, 서버 배포, Git 태그와 GitHub Release 생성, GitLab 미러링을 차례로 한다. 앞 단계가 실패하면 배포와 릴리스 생성을 하지 않는다(D481, D504).

- 이미지 태그는 `<서비스>-<커밋 앞 7자리>`다(D472).
- 이미지를 올리다 실패하면 그 이미지만 10초 간격으로 8번까지 올린다(D588). 끝내 실패하면 배포하지 않고 멈춘다.
- 배포 버전은 최신 `vX.Y.Z` 태그를 기준으로 계산한다(없으면 `0.1.0` 기준). `dev → main` PR에 라벨이 없으면 patch를 올리고(`v0.1.0` → `v0.1.1`), `minor` 라벨이면 minor(`v0.2.0`), `major` 라벨이면 major(`v1.0.0`)를 올린다(D504).
- 계산한 버전은 `web` 이미지 빌드 시 `APP_VERSION`(`VITE_APP_VERSION`)으로 주입되어 인게임 메인화면 타이틀 좌측 하단에 표시된다(D505).
- 게임 그림 주소에도 같은 버전이 붙는다(`/game/hall.png?v=0.2.1`). 배포할 때마다 브라우저가 그림을 새로 받는다(D536).
- 서버 배포가 성공하면 해당 커밋에 `vX.Y.Z` 태그와 GitHub Release를 만들고, 이어서 `mirror-to-gitlab`을 호출해 태그까지 GitLab에 복제한다(D506). 릴리스 본문은 직전 태그 이후 커밋 이력을 바탕으로 GitHub Models가 한국어 패치노트로 요약하고, 호출에 실패하면 GitHub 기본 변경 내역 생성(`--generate-notes`)으로 대체한다(D507).
- 서버 배포는 서버에 설치한 러너(runner — 작업을 받아 실행하는 프로그램)가 한다. GitHub이 서버에 접속하지 않는다(D473).
- 배포가 겹치면 앞의 것을 취소한다(D483). 컨테이너를 바꾸는 중에 끊길 수 있고, 뒤의 배포가 다시 맞춘다.
- `main`의 최신 커밋이 아니면 배포하지 않는다. 지난 실행을 다시 돌려도 배포되지 않으므로 되돌릴 때는 [롤백](#롤백)을 쓴다.
- 검사 결과는 GitHub의 PR과 Actions 화면에 보인다.
- 배포는 컨테이너를 띄운 뒤 DAG를 다시 읽고 등록된 DAG를 모두 켠다(D399). 일부러 꺼 둔 DAG도 다시 켜진다.
- 컨테이너를 띄운 직후 Elasticsearch를 최대 5분 기다렸다가 인덱스를 준비한다(D527). 실패해도 DAG 켜기까지 마친 뒤 배포를 실패로 끝내고 릴리스를 만들지 않는다. 새 컨테이너는 이미 떠 있으므로 게시판은 새 코드로 돈다.

## 구성

- 밖으로 여는 포트는 `web`(nginx)의 80과 443뿐이다.
- Postgres, Elasticsearch, Airflow는 서버의 `127.0.0.1`에만 열린다(D88). 보려면 SSH 터널을 쓴다.
- Elasticsearch 보안(D76)과 Airflow 로그인(D81)은 꺼져 있다. 포트를 밖에 열면 누구나 읽고 쓴다.
- `api`는 gunicorn sync 워커, timeout 30초다(D89). 워커 수는 `GUNICORN_WORKERS`로 정한다.
- `migrate`는 일회용 컨테이너다. 마이그레이션과 `collectstatic`을 실행하고 끝난다. `api`와 Airflow 컨테이너는 이것이 끝난 뒤에 뜬다.
- Airflow는 구성 요소마다 컨테이너가 다르다(D400). `airflow`(api-server), `airflow-scheduler`, `airflow-dag-processor`, `airflow-triggerer`가 계속 떠 있고, `airflow-init`은 Airflow DB를 준비하고 끝난다. 하나가 죽으면 그 컨테이너만 다시 뜬다.
- `certbot`은 12시간마다 갱신을 시도한다. `web`은 6시간마다 인증서를 다시 고르고 reload한다.
- 모니터링은 컨테이너 8개다(D529, D545). `grafana`가 화면, `prometheus`가 수집과 저장, `node-exporter`가 서버 전체, `cadvisor`가 컨테이너마다, `blackbox`가 살아 있는지, `vector`가 API 응답 시간과 오류 수집, `loki`가 오류 보관을 맡는다. `grafana-db`는 그라파나가 쓸 읽기 전용 DB 계정을 만들고 끝난다. 나머지 서비스는 이 컨테이너들을 기다리지 않으므로 모니터링이 죽어도 사이트는 돈다. 배포할 때 모니터링을 띄우지 못하면 사이트를 다 띄운 뒤에 배포를 실패로 표시한다.
- 컨테이너 로그는 컨테이너마다 200MB 파일 5개까지 남긴다(D480). Airflow 작업 로그 파일(`airflow-logs` 볼륨)은 이 제한에 들지 않는다.

## 도메인

1. Namecheap에서 도메인을 사고, 네임서버(nameserver — 도메인 주소록을 관리하는 서버)를 Cloudflare 것으로 바꾼다.
2. Cloudflare에 서버 공인 IP로 A 레코드를 만들고 Proxy를 끈다(DNS only, 회색 구름)(D475).

## GitHub 설정

1. 공개 저장소를 만든다. 코드와 전체 이력이 공개되므로 올라가면 안 되는 자료가 없는지 먼저 확인한다.
2. GitLab 미러링: GitLab 프로젝트의 보호 브랜치를 풀고, `read_repository`와 `write_repository` 권한의 Access Token을 만든다. GitHub의 Settings → Secrets and variables → Actions → Secrets에 `GITLAB_MIRROR_TOKEN`(토큰)과 `GITLAB_REPO_URL`(`lab.ssafy.com/<그룹>/<프로젝트>.git`)을 넣는다.
3. Settings → Actions → General에서 "Require approval for all external contributors"를 고른다. 남의 PR이 우리 서버의 러너에서 실행되는 것을 막는 장치다. 내용을 읽지 않은 PR 워크플로는 승인하지 않는다. 같은 화면의 Workflow permissions는 읽기 전용으로 둔다.
4. Settings → Secrets and variables → Actions → Variables에 `DEPLOY_PATH`(서버의 배포 디렉터리)를 넣는다.
5. Settings → Rules → Rulesets에 `main` 규칙을 만든다. 삭제 금지, 강제 push 금지, PR 필수를 켠다.
6. PR 라벨 `minor`와 `major`를 만들어 둔다. `dev → main` PR에 붙이면 다음 배포 버전의 minor 또는 major 자리가 올라간다.

## 서버 준비 (서버가 생긴 뒤)

Oracle Cloud 오사카 리전(`ap-osaka-1`)을 쓴다(D474).

- `VM.Standard.E5.Flex`(AMD x86_64), 2 OCPU, 24GB, Ubuntu 24.04. 공인 IP는 고정(Reserved)이다.
- 가입 때 받은 30일 무료 크레딧으로 쓴다. 크레딧은 2027-01-19에 끝난다. 그 뒤에는 과금되거나 서버를 옮겨야 한다.
- 홈 리전(home region — 무료 자원을 쓰는 지역)은 가입 뒤에 못 바꾼다.

1. 방화벽 두 겹을 연다. VCN Security List에서 80과 443은 모두에게, 22는 내 IP에만 연다. Oracle의 Ubuntu는 OS 안에도 방화벽(iptables)이 있으므로 Docker를 설치하기 전에 아래를 실행한다.

```
sudo iptables -I INPUT -p tcp -m multiport --dports 80,443 -j ACCEPT
sudo netfilter-persistent save
```

2. Docker와 Docker Compose를 설치한다.
3. Elasticsearch를 위해 `sudo sysctl -w vm.max_map_count=262144`를 하고 `/etc/sysctl.conf`에도 적는다.
4. 러너 전용 사용자를 만들고 `docker` 그룹에 넣는다. `docker` 그룹은 root 권한과 같다.
5. 배포 디렉터리를 만들어 그 사용자 소유로 하고 `.env`를 둔다. 키 이름은 `.env.example`에 있다. 운영에서 채울 키:
   - `DOMAIN`, `CERTBOT_EMAIL`
   - `IMAGE_REPO`: `ghcr.io/<계정>/<저장소>`. 모두 소문자로 적는다
   - `GUNICORN_WORKERS`
   - `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY`, `INTERNAL_API_KEY`, `REALTIME_TICKET_SECRET`, `AIRFLOW_FERNET_KEY`, `AIRFLOW_JWT_SECRET`
   - `GRAFANA_DB_PASSWORD`. `openssl rand -hex 32`로 만든다. 비어 있으면 배포가 멈춘다
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. [ALERT_SETUP.md](ALERT_SETUP.md)대로 만든다. 비어 있으면 배포가 멈춘다
   - `GITHUB_TOKEN`, `MATTERMOST_WEBHOOK_URL`, `MATTERMOST_SLASH_TOKEN`, `MATTERMOST_SLASH_COMMAND`
   - `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, `GITHUB_OAUTH_REDIRECT_URI`, `GITHUB_TOKEN_ENCRYPTION_KEY`. 운영용 OAuth App을 따로 만들고 callback URL은 `https://<DOMAIN>/github/connected`로 한다
   - `LLM_API_KEY`. 비우면 AI 기능이 꺼진다. `LLM_BASE_URL`, `LLM_MODEL`은 기본값이 있다. 안내원 채팅과 추천 이유 문장만 다른 업체의 모델로 쓰려면 `CHAT_API_KEY`, `CHAT_BASE_URL`, `CHAT_MODEL`을 따로 채운다. 비우면 `LLM_*` 값을 쓴다
   - `BACKUP_S3_ENDPOINT`, `BACKUP_S3_REGION`, `BACKUP_S3_BUCKET`, `BACKUP_S3_ACCESS_KEY`, `BACKUP_S3_SECRET_KEY`. [DB 백업](#db-백업)을 본다
   - `IMAGE_TAG`는 `deploy.sh`가 쓴다. 비워 둬도 된다
6. 그 사용자로 러너를 설치한다. GitHub 저장소의 Settings → Actions → Runners → New self-hosted runner(Linux, x64)에 나오는 명령을 따르고 서비스로 등록한다.

```
sudo ./svc.sh install <러너 사용자>
sudo ./svc.sh start
```

7. SSAFY Mattermost에 슬래시 커맨드를 등록하고 발급된 토큰을 `MATTERMOST_SLASH_TOKEN`에 채운다. 팀마다 등록했으면 토큰을 쉼표로 잇는다. 절차와 콜백 주소는 [MATTERMOST_AUTH.md](MATTERMOST_AUTH.md)에 있다.

## 첫 배포

1. GitHub에서 `dev → main` PR을 merge하고 `deploy` 워크플로가 성공하는지 본다.
2. [첫 인증서 발급](#첫-인증서-발급)
3. [DB 백업](#db-백업)을 한 번 손으로 실행하고 버킷에 파일이 생기는지 본다.

## 첫 인증서 발급

처음에는 인증서가 없어서 `web`이 자체 서명 인증서로 뜬다. 첫 배포로 스택이 뜬 상태에서 발급한다.

1. 시험 삼아 `CERTBOT_STAGING=1 sh scripts/deploy/init-cert.sh`를 먼저 돌린다. 스테이징(staging — 발급 한도가 느슨한 연습 서버) 인증서는 브라우저가 믿지 않는다.
2. 성공하면 `live` 인증서를 정리해야 한다. 스테이징이 `live`에 남기 때문에, 서버에서 `letsencrypt` 볼륨을 직접 확인하고 지운 뒤 `sh scripts/deploy/init-cert.sh`로 진짜를 받는다.
3. 스크립트는 발급 뒤 `select-ssl.sh`를 실행하고 nginx를 reload한다.

한도: 같은 도메인은 주당 5회까지 발급된다. 연습은 스테이징으로 한다.

## DB 백업

`database_backup` DAG가 6시간마다(0, 6, 12, 18시) app DB를 `pg_dump`로 떠서 `app-db/<시각>.dump`로 올린다(D476, D477, D478).

저장소 준비(OCI):

1. 비공개 버킷을 만든다.
2. 사용자 설정에서 Customer Secret Key를 만든다. 액세스 키와 비밀 키가 된다(D479).
3. `.env`를 채운다. 주소는 `https://<네임스페이스>.compat.objectstorage.<리전>.oraclecloud.com`, 리전은 `ap-osaka-1` 같은 식별자다.
4. Object Storage 서비스가 파일을 지울 수 있게 정책(policy)을 추가한다. `Allow service objectstorage-<리전> to manage object-family in compartment <구획 이름>`
5. 버킷에 7일 지난 객체를 지우는 수명 주기 규칙(lifecycle rule)을 만든다.

손으로 한 번 실행:

```
docker compose -f docker-compose.prod.yml exec -T airflow-scheduler airflow dags trigger database_backup
```

- 실패는 Airflow 화면에만 보인다(D95). 7일 넘게 실패하면 수명 주기 규칙 때문에 남는 백업이 없어진다.
- 백업하지 않는 것: 프로필 사진(볼륨 `profile-photos`. 서버를 옮길 때는 이 볼륨을 따로 복사한다. 없으면 닉네임 첫 글자로 보인다, D578), Elasticsearch(색인은 DB에서 다시 만든다. 벡터는 [SEARCH.md](SEARCH.md)를 본다), Airflow 실행 기록, `.env`.
- `.env`는 사본을 안전한 곳에 따로 둔다. `GITHUB_TOKEN_ENCRYPTION_KEY`가 없으면 복원한 DB의 GitHub 토큰을 풀 수 없다.

### 복원

파일을 버킷에서 내려받고 서버의 배포 디렉터리에서 실행한다. 새 DB에 먼저 복원한 뒤 이름을 바꾸므로 복원이 실패해도 기존 DB는 남는다.

```
APP="api realtime airflow airflow-scheduler airflow-dag-processor airflow-triggerer grafana"
docker compose -f docker-compose.prod.yml stop $APP
docker compose -f docker-compose.prod.yml exec -T postgres createdb -U app app_restore
docker compose -f docker-compose.prod.yml exec -T postgres pg_restore -U app -d app_restore --no-owner --no-privileges --exit-on-error < 백업.dump
docker compose -f docker-compose.prod.yml exec -T postgres psql -U app -d postgres -c 'ALTER DATABASE app RENAME TO app_old' -c 'ALTER DATABASE app_restore RENAME TO app'
docker compose -f docker-compose.prod.yml up -d
```

마지막 `up -d`가 `grafana-db`를 다시 실행해 그라파나 계정의 읽기 권한을 새로 준다. 확인이 끝나면 `app_old`를 지운다.

## 관리 화면 접근 (SSH 터널)

```
ssh -N -L 9200:127.0.0.1:9200 -L 8090:127.0.0.1:8090 -L 15432:127.0.0.1:15432 -L 3000:127.0.0.1:3000 사용자@서버
```

- 모니터링: http://localhost:3000
- Elasticsearch: http://localhost:9200
- Airflow: http://localhost:8090
- Postgres: localhost:15432

## 모니터링

SSH 터널을 연 뒤 http://localhost:3000 을 연다. 로그인은 없다(D530). 5초마다 새로 고친다.

- 화면과 수집 설정은 `infra/monitoring`에 있다. 화면에서 고친 것은 저장되지 않는다. 파일을 고쳐 배포한다.
- 상태 값은 30일 또는 10GB까지 남는다(D531). 활동 로그 통계는 최근 7일이다.
- "API 응답 속도"는 nginx가 요청을 받은 때부터 응답을 다 보낸 때까지다(D532). 요청이 없던 시간은 비어 있다.
- 맨 위 칸은 최근 5분의 p50(절반이 이 시간 안에 끝남)과 p95(100번 중 95번이 이 시간 안에 끝남)다. 평균이 아니다.
- 배포하면 응답 속도 집계가 0부터 다시 시작한다. 이때 API마다 첫 요청 한 건은 세지 않는다. 요청 수와 오류율은 첫 요청부터 센다.
- "API 오류율"과 "분당 요청 수"는 `/api/` 요청만 센다. 게임 이동과 그림 파일은 "네트워크 트래픽 추이"에만 들어간다.
- "서버 디스크"는 Docker가 데이터를 두는 디스크의 사용률이다.
- 아래쪽 통계 세 칸만 오류면 `docker compose -f docker-compose.prod.yml logs grafana-db`를 본다. `activity_events` 테이블이 없으면 실패한다.

### 텔레그램 알림

| 알림 | 보내는 때 | 보내는 곳 |
|---|---|---|
| 서비스 멈춤 | API나 게임 서버가 2분 넘게 응답하지 않을 때 | 그라파나 |
| Airflow 멈춤 | scheduler나 dag-processor가 5분 넘게 멈춰 있을 때 | 그라파나 |
| API 오류율 높음 | 최근 5분의 5xx 비율이 5%를 넘은 채 1분이 지났을 때 | 그라파나 |
| 서버 디스크 부족 | 90%를 넘은 채 5분이 지났을 때 | 그라파나 |
| 예약 작업 실패 | 재시도까지 모두 실패할 때마다 | Airflow |

- 그라파나 알림은 문제가 시작될 때 한 번, 풀릴 때 한 번 온다. 풀리지 않은 채로 그라파나가 다시 시작되면(배포 포함) 한 번 더 온다.
- "값을 읽지 못했습니다"는 서비스가 아니라 모니터링 도구가 멈췄다는 뜻일 수 있다.
- 예약 작업은 실패할 때마다 온다. Elasticsearch가 멈추면 1분마다 도는 색인 작업 셋이 모두 실패해 한 시간에 60개쯤 온다.
- 메모리 부족 등으로 예약 작업의 프로세스가 강제 종료돼도 알림이 온다(D553). 이때는 오류 기록에 원인이 없으니 `docker compose -f docker-compose.prod.yml logs airflow-scheduler`와 `free -h`를 본다.
- 서버가 통째로 죽으면 어떤 알림도 오지 않는다. 바깥에서 확인하는 UptimeRobot에 `https://도메인/api/v1/health`를 등록한다.
- 기준은 `infra/monitoring/grafana/provisioning/alerting/rules.yaml`에 있다. 로컬에서는 알림을 보내지 않는다.

봇 만들기, `.env` 채우기, UptimeRobot 등록은 [ALERT_SETUP.md](ALERT_SETUP.md)를 따라 한다.

### 오류 기록

모니터링 화면의 "오류 수 추이"와 "오류 기록"에서 본다(D545). API, 게임 서버, 예약 작업의 오류가 최신순으로 쌓이고 30일 뒤에 지워진다.

- 한 줄은 `[난 곳] 원인 | 하던 일 | 회원 번호`다. 누르면 오류가 난 줄(스택 트레이스)까지 펼쳐진다.
- 맨 위의 "오류 검색"에 회원 번호(`users.id`)나 주소, 오류 이름을 넣으면 그것만 남는다. 대문자와 소문자를 구별한다.
- 검색어 같은 주소 뒤의 값과 요청 본문은 남기지 않는다. 다만 오류 문구 자체에 값이 들어 있을 수 있으니 밖에 그대로 붙이지 않는다.
- 4xx와 등록하지 않은 도메인으로 온 요청은 남기지 않는다. `web` 로그에서 주소와 상태만 본다.
- 예약 작업은 재시도까지 실패한 것만 나온다. 자세한 과정은 Airflow 화면에서 본다.
- 목록이 비었는데 오류율이 높으면 수집이 멈춘 것이다. `docker compose -f docker-compose.prod.yml logs vector loki`를 본다. 그동안의 오류는 컨테이너 로그에 회원 번호 없이 남는다.

```
docker compose -f docker-compose.prod.yml logs --since 1h --no-log-prefix api | grep -A 60 ' ERROR '
```

## ES 인덱스 만들기

배포할 때마다 `deploy.sh`가 `infra/elasticsearch/create-indices.sh`를 실행한다. 없는 인덱스는 만들고, 이미 있는 인덱스에는 없던 필드만 더한다. 문서는 건드리지 않는다.

- 컨테이너가 뜬 뒤 인덱스가 준비될 때까지는 새 필드가 든 문서의 색인이 실패할 수 있다. 다음 1분 주기에 다시 옮긴다.
- 필드의 타입이 바뀌었으면 배포가 실패한다. [SEARCH.md](SEARCH.md)의 "매핑을 바꿀 때"대로 인덱스를 옮긴다.

배포 밖에서 손으로 실행할 때는 아래와 같다.

```
ELASTICSEARCH_URL=http://localhost:9200 sh infra/elasticsearch/create-indices.sh
```

SSH 터널을 연 상태에서 실행한다. 인덱스 정의는 [SEARCH.md](SEARCH.md)에 있다.

## 롤백

이전에 성공한 태그로 서버에서 다시 배포한다.

```
sh scripts/deploy/deploy.sh <이전 태그>
```

- GHCR 패키지가 비공개면 먼저 `docker login ghcr.io`를 한다. `read:packages` 권한의 토큰을 쓴다.
- compose 파일은 마지막 배포의 것을 그대로 쓴다.
- DB 마이그레이션은 되돌려지지 않는다. 마이그레이션이 든 배포를 되돌리려면 먼저 코드가 이전 스키마와 호환되는지 확인한다.
- `main`이 다시 갱신되면 최신으로 배포된다.

## 손으로 배포 (Actions를 못 쓸 때)

`write:packages` 권한의 토큰으로 `docker login ghcr.io`를 한 뒤 올린다. 서버가 x86_64라서 Apple Silicon Mac에서는 `DOCKER_DEFAULT_PLATFORM=linux/amd64`를 붙여 빌드한다.

```
DOCKER_DEFAULT_PLATFORM=linux/amd64 IMAGE_REPO=ghcr.io/계정/저장소 IMAGE_TAG=$(git rev-parse --short=7 HEAD) APP_VERSION=0.1.1 sh scripts/deploy/build-images.sh push
```

`docker-compose.prod.yml`, `scripts/deploy`, `infra/postgres/init`, `infra/elasticsearch`, `infra/monitoring`이 바뀌었으면 서버의 배포 디렉터리에 복사하고, 서버에서 `sh scripts/deploy/deploy.sh <태그>`를 실행한다.

## 쿠키

운영(`DJANGO_DEBUG=false`)에서 Django의 CSRF와 세션 쿠키에는 `Secure`가 붙는다. 토큰 쿠키(D33)의 `secure`는 `AUTH_COOKIE_SECURE` 설정을 따른다. 운영 모드에서 토큰 쿠키를 확인한 기록은 아직 없다.

## 로컬에서 운영 모드 확인

```
IMAGE_REPO=local/insa IMAGE_TAG=local sh scripts/deploy/build-images.sh
docker compose --env-file 임시.env -p insaprod -f docker-compose.prod.yml up -d
```

`임시.env`에 `DOMAIN=localhost`, `HTTP_PUBLISH_PORT=8080`, `HTTPS_PUBLISH_PORT=8443`과 비밀값 7개를 임의로 채운다. 실제 `.env`는 건드리지 않는다. 확인이 끝나면 `docker compose -p insaprod -f docker-compose.prod.yml down -v`로 이 프로젝트의 볼륨까지 정리한다.

## 확인된 것과 아닌 것

2026-12-15 로컬에서 운영 모드로 확인한 것:

- 이미지 5개 빌드.
- 전체 스택 기동, healthy.
- HTTPS 화면, SPA 새로고침 경로.
- `/api/v1/health`, `/realtime/health`.
- 웹소켓 업그레이드 101.
- `/internal/` 404.
- `/admin/` 정적 파일(CSS) 200.
- http에서 https로 301.
- Django CSRF 쿠키에 `Secure`.
- 인증서 선택: 처음에는 자체 서명, `live` 인증서가 생기면 그것으로 전환.
- ES, Airflow, Postgres는 `127.0.0.1`에만 열림(같은 망의 다른 IP로 접속 거부).
- gunicorn 실행 인자: sync, 워커 2, timeout 30.
- ES nori 플러그인, Airflow 토큰과 DAG 목록.

2026-12-20 로컬에서 운영 모드로 확인한 것(D399·D400):

- Airflow 컨테이너 넷이 healthy.
- 배포 스크립트의 DAG 다시 읽기와 모두 켜기. 이미 켜져 있어도 오류 없이 끝남.
- 켠 뒤 `healthcheck` DAG 실행 성공, 작업 로그를 Airflow 화면 API로 읽음.

2026-12-21 로컬 컨테이너로 확인한 것:

- `ci` 워크플로의 검사 명령. api 356개, pipeline 135개, realtime 42개 테스트와 client 타입 검사 통과.
- 워크플로 문법(actionlint), compose 설정, 이미지 5개 빌드.
- 백업 DAG 실행(가짜 S3 서버)과 올린 파일의 복원. PostgreSQL 17에서 46개 테이블의 행 수가 같음.

2026-12-22 로컬에서 운영 모드로 확인한 것(D529~D535):

- 화면의 접속자, 조회 수, 검색어 숫자가 넣은 데이터와 같음.
- API 요청 443건을 보내는 동안 로그 파일을 두 번 바꿔도 443건이 모두 집계됨.
- API와 게임 서버를 내리면 "멈춤"으로 바뀜.
- Docker 28과 29에서 컨테이너별 값이 나옴.
- 그라파나 DB 계정은 허용한 열만 읽고, 쓰기와 다른 표 읽기는 거부됨.
- 위 복원 절차를 그대로 실행한 뒤 통계가 다시 나옴.

확인하지 못한 것:

- Oracle 서버에서의 모니터링 메모리와 디스크 사용량. 로컬에서는 모니터링 전체가 약 460MB를 썼다.

- GitHub Actions의 검사·배포 실제 실행, GHCR push, 서버 러너 배포.
- OCI Object Storage 업로드, 정책, 수명 주기 규칙.
- Oracle 서버에서의 메모리 사용량과, SSAFY LLM 프록시 호출.
- 실제 Let's Encrypt 발급과 갱신(도메인과 서버 필요).
- 80과 443이 아닌 포트에서의 리다이렉트. 리다이렉트는 `https://$host$request_uri`라서 포트를 버린다. 운영은 표준 포트라 문제없다.
- 오래된 태그 이미지 정리. `docker image prune -f`는 태그 없는 이미지만 지운다.
