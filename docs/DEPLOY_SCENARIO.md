# 인력싸무소 배포 시나리오 및 단계별 실행 계획서

작성일: 2026-12-21 (수정: 2026-12-24)  
대상 프로젝트: 인력싸무소 (`inryeokssamuso`)  
메인 GitHub 저장소: `https://github.com/seophohoho/inryeokssamuso` (`Public`, 개발 브랜치 `dev` / 배포 브랜치 `main`)  
미러 GitLab 저장소: `https://lab.ssafy.com/seop0937/final-pjt`

> 이 문서는 **아직 서버·도메인이 없고 GitHub 빈 저장소(`seophohoho/inryeokssamuso`)만 만든 상태에서 시작해, GitLab 이관·자동 미러링·도메인 접속·HTTPS·자동 배포·DB 백업까지 완료하는 전체 여정**을 클릭 하나, 명령어 한 줄까지 빠짐없이 정리한 실행 계획서입니다.  
> 위에서부터 순서대로 체크박스를 지워 나가면 배포가 끝나도록 구성했습니다.

---

## 0. 전체 그림 한눈에 보기

### 목표 아키텍처와 비용

| 영역                  | 사용할 서비스                                      | 역할                                                                     | 예상 비용                                  |
| --------------------- | -------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------ |
| 도메인 구매           | **Namecheap**                                      | 도메인 소유권 관리 (예: `.com`, `.kr`, `.site` 등)                       | 연 $2~$13 (도메인 확장자별 상이)           |
| DNS / 보안 프록시     | **Cloudflare (Free)**                              | 네임서버, DNS 관리, 선택적 DDoS 방어·프록시                              | **무료 ($0)**                              |
| 운영 서버             | **Oracle Cloud (30일 무료 크레딧 SGD 400)**        | AMD E5.Flex (x86_64), 2 OCPU (4 vCPU), 16 GB RAM, 120 GB 디스크, 고정 IP | **무료 ($0)** (2027-01-19까지 크레딧 차감) |
| DB 백업 저장소        | **OCI Object Storage (Always Free)**               | PostgreSQL 6시간 주기 자동 백업 보관 (20 GB 무료)                        | **무료 ($0)**                              |
| 메인 코드 저장소      | **GitHub (`Public`, `seophohoho/inryeokssamuso`)** | 모든 개발·PR·브랜치 관리의 중심 (Single Source of Truth)                 | **무료 ($0)**                              |
| 제출/동기화 저장소    | **SSAFY GitLab (`lab.ssafy.com`)**                 | GitHub에 push할 때마다 자동으로 복제되는 미러 저장소                     | **무료 ($0)**                              |
| CI/CD & 이미지 저장소 | **GitHub Actions + GHCR**                          | 자동 테스트, x86_64 이미지 빌드, 자동 배포, GitLab 미러링                | **무료 ($0)** (Public 무제한 무료)         |
| SSL/TLS 인증서        | **Let's Encrypt (`certbot`)**                      | 무료 HTTPS 인증서 발급 및 12시간 주기 자동 갱신                          | **무료 ($0)**                              |

### 흐름도 1: 개발 · GitLab 미러링 · 자동 배포 파이프라인

```mermaid
flowchart TD
  Dev["개발자 로컬 (inryeokssamuso)"] -->|"1. 작업 브랜치 push / PR"| GH["GitHub 메인 저장소 (seophohoho/inryeokssamuso, Public)"]
  GH -->|"2-A. 모든 push/delete 즉시 실행"| MirrorWF["Actions: mirror-to-gitlab"]
  MirrorWF -->|"브랜치·태그 전체 자동 복제"| GL["SSAFY GitLab (lab.ssafy.com/seop0937/final-pjt)"]

  GH -->|"2-B. dev·작업 브랜치 push/PR"| CIWF["Actions: ci (ubuntu-24.04)"]
  CIWF -->|"api/client/realtime/pipeline 검사"| CICheck["테스트 통과 확인"]

  GH -->|"3. dev -> main PR 머지"| DeployWF["Actions: deploy"]
  DeployWF -->|"검사 통과 후 5개 이미지 x86_64 빌드"| GHCR["GHCR (ghcr.io/seophohoho/inryeokssamuso)"]
  DeployWF -->|"4. 배포 작업 전달"| Runner["Oracle 서버 Self-Hosted Runner"]
  Runner -->|"5. 이미지 pull + deploy.sh 실행"| Stack["Docker Compose 운영 스택"]
```

### 흐름도 2: 사용자 접속 및 Oracle 서버 내부 구성

```mermaid
flowchart LR
  User["사용자 브라우저"] -->|"도메인 조회"| NC["Namecheap (네임서버 위임)"]
  NC -->|"DNS 응답"| CF["Cloudflare DNS / Proxy"]
  CF -->|"80 / 443 (HTTPS, WSS)"| OCI_FW["Oracle VCN 방화벽 + Ubuntu iptables"]
  OCI_FW --> Web["web 컨테이너 (Nginx + Vue/Phaser 정적 파일)"]

  subgraph Oracle["Oracle Cloud (오사카 리전, AMD E5.Flex x86_64, 2 OCPU / 16 GB)"]
    Web -->|"/api, /admin"| API["api (Django + Gunicorn)"]
    Web -->|"/realtime, WebSocket"| RT["realtime (Colyseus)"]
    Web -->|"/static"| Static["static-data 볼륨"]
    Cert["certbot (12시간마다 갱신)"] -.->|"인증서 볼륨 공유"| Web
    RT -->|"/internal/v1"| API
    API --> PG[("PostgreSQL 17 (127.0.0.1:15432)")]
    API --> ES[("Elasticsearch 9.6 (127.0.0.1:9200)")]
    AF["Airflow 4종 컨테이너 (127.0.0.1:8090)"] --> PG
    AF --> ES
  end

  AF -->|"6시간마다 pg_dump 업로드"| Bucket[("OCI Object Storage (20 GB 무료)")]
  API -->|"슬래시 인증·알림"| MM["SSAFY Mattermost"]
  API -->|"OAuth·AI 추천"| Ext["GitHub OAuth / Claude · OpenAI"]
```

### 전체 실행 순서 로드맵

| 단계        | 작업 내용                                                                           | 예상 시간 | 선행 조건                               |
| ----------- | ----------------------------------------------------------------------------------- | --------: | --------------------------------------- |
| **Phase 1** | GitHub(`seophohoho/inryeokssamuso`) 점검 + GitLab 이관(`master→main`) + 자동 미러링 |      20분 | 없음                                    |
| **Phase 2** | Oracle Cloud 가입 + 오사카 리전 AMD x86_64 서버 생성 + 고정 IP + 방화벽             |      30분 | 해외 결제 가능 카드 (인증용, 청구 없음) |
| **Phase 3** | Namecheap 도메인 구매 + Cloudflare 연결 + A 레코드 등록                             |      20분 | Phase 2 (서버 고정 IP)                  |
| **Phase 4** | Oracle 서버 초기 세팅 (Swap, Docker, ES 설정, `.env`, 백업 버킷)                    |      30분 | Phase 2, Phase 3                        |
| **Phase 5** | 외부 서비스 연동 (GitHub OAuth App, PAT, Mattermost 슬래시 커맨드, AI 키)        |      20분 | Phase 3 (도메인 확정)                   |
| **Phase 6** | 코드 준비 + GitHub Actions(미러/CI/배포) + Self-Hosted Runner 설치                  |      30분 | Phase 1, Phase 4                        |
| **Phase 7** | 첫 자동 배포 + SSL 인증서 발급 + ES 색인 + 관리자 생성 + 백업 테스트                |      25분 | Phase 5, Phase 6                        |
| **Phase 8** | 최종 동작 검증 + Cloudflare 프록시 전환(선택) + 운영·롤백 가이드                    |      15분 | Phase 7                                 |

---

## 사전 체크: 지금 저장소에 이미 있는 것 vs 바꿔야 할 것

이 프로젝트를 바로 배포하기 전에, 현재 로컬 저장소 상태를 먼저 알고 가면 작업이 훨씬 빨라집니다.

> **2026-12-24 기준**: 아래 2번과 3번, 그리고 Phase 6-1은 모두 `dev`에 반영됐습니다. AI 키 이름은 이후 `LLM_*`에서 `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`로 바뀌었습니다(D644).

1. **현재 `dev` 브랜치에 이미 있는 운영 인프라 파일**
   - `docker-compose.prod.yml`, `scripts/deploy/build-images.sh`, `scripts/deploy/deploy.sh`, `scripts/deploy/init-cert.sh`
   - `infra/nginx/Dockerfile`, `infra/nginx/templates/default.conf.template`, `infra/nginx/entrypoint/*`
   - `infra/elasticsearch/Dockerfile`, `infra/elasticsearch/create-indices.sh`, `infra/postgres/init/01-airflow.sql`
2. **현재 `dev` 브랜치에 빠져 있거나 수정이 필요한 것**
   - `docker-compose.prod.yml`에 `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` 전달이 빠져 있어 운영에서 AI 기능이 꺼집니다.
   - 컨테이너 로그 크기 제한(`max-size`, `max-file`)이 없어 장기간 운영 시 디스크가 가득 찰 수 있습니다.
   - 이미지 주소 환경 변수 이름이 `DOCKERHUB_REPO`로 되어 있어 GHCR을 쓰려면 `IMAGE_REPO`로 통일하는 편이 깔끔합니다.
   - `.github/workflows/` 아래 워크플로 파일(`mirror-to-gitlab.yml`, `ci.yml`, `deploy.yml`)이 아직 `dev`에 없습니다.
3. **로컬의 미머지 브랜치 `feat/deploy-cicd` 참고**
   - 로컬에 이미 `feat/deploy-cicd` 브랜치가 있으며, 여기에는 LLM 키 전달, 로그 제한, `IMAGE_REPO` 변경, DB 백업 DAG(`database_backup.py`), `ci.yml`, `deploy.yml`이 구현되어 있습니다.
   - **주의할 차이점 2가지**:
     1. `feat/deploy-cicd`의 문서(`AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md`)는 **"GitLab 메인 → GitHub 공개 미러"** 전제로 작성되어 있습니다.
     2. `feat/deploy-cicd`의 워크플로(`ci.yml`, `deploy.yml`)는 배포 브랜치가 **`master`**로 적혀 있습니다.
   - 이번 계획서대로 **"GitHub Public 메인(`seophohoho/inryeokssamuso`, `main` 브랜치) → SSAFY GitLab 자동 미러"** 로 전환하므로, `feat/deploy-cicd`의 유용한 코드(compose 보강, DB 백업 DAG, `ci.yml`, `deploy.yml`)는 살리되 **`master`를 `main`으로 바꾸고, `mirror-to-gitlab.yml`을 추가하며, `AGENTS.md`·`docs/DEPLOY.md`의 저장소 방향 규칙을 GitHub 메인 기준으로 고쳐서 반영**하면 됩니다.

---

## Phase 1. GitHub(`seophohoho/inryeokssamuso`) 이관 · `main` 브랜치 전환 · 자동 미러링 구축

> **핵심 원칙**: 이 단계가 끝나면 **GitHub(`https://github.com/seophohoho/inryeokssamuso`)가 유일한 메인 저장소**가 됩니다. 앞으로 모든 코드 push, Pull Request(PR), 브랜치 병합은 **반드시 GitHub에서만** 합니다. SSAFY GitLab(`https://lab.ssafy.com/seop0937/final-pjt`)은 GitHub에 push될 때마다 자동으로 똑같이 복제되는 거울(미러)로만 둡니다.

### 1-1. Public 저장소 운영 시 장점과 필수 사전 확인 2가지

`seophohoho/inryeokssamuso`를 **Public**으로 운영하면 무료 혜택이 훨씬 큽니다.

| 항목                       | Public 저장소 (`seophohoho/inryeokssamuso`) 적용 사항                                                                                                                               |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GitHub Actions (x64)       | `ubuntu-24.04` (**4 vCPU / 16 GB RAM**) **무제한 100% 무료**                                                                                                                        |
| GHCR 컨테이너 이미지       | 공개 패키지 저장·전송 **무제한 무료**                                                                                                                                               |
| **주의 1: 공개 자료 점검** | 커밋 이력 전체가 인터넷에 공개됨 → `docs/16-F-1-12.pdf` 등 SSAFY 배포 자료를 공개해도 되는지 먼저 확인하고, 안 된다면 push 전에 제거할 것 (2026-12-21 검사 기준 비밀값 유출은 없음) |
| **주의 2: 러너 보안 필수** | 누구나 포크해서 PR을 열 수 있으므로, **Self-Hosted Runner 설치(Phase 6-3) 전에 반드시 `Require approval for all external contributors`를 켜야 함**                                  |

### 1-2. 이미 만든 GitHub 저장소(`https://github.com/seophohoho/inryeokssamuso`) 상태 확인 (클릭 순서)

이미 `https://github.com/seophohoho/inryeokssamuso` 저장소를 만드셨으므로 아래 2가지만 확인합니다.

1. [https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso)에 접속합니다.
2. 저장소 이름 옆 배지가 **`Public`**인지 확인합니다.
   - 만약 아직 `Private`이라면: 상단 **`Settings`** → **`General`** 맨 아래 **Danger Zone** → **`Change repository visibility`** → **`Change to public`** 클릭해 Public으로 전환합니다.
3. 저장소 메인 화면이 비어 있는지 확인합니다.
   - 만약 생성 시 `Add README`를 체크해 `main` 브랜치에 초기 커밋 1개가 이미 생겼다면, 바로 아래 1-3 단계에서 `--force` 옵션으로 깔끔하게 덮어쓰면 됩니다.

### 1-3. SSAFY GitLab의 모든 커밋·브랜치·태그를 GitHub로 이관 (`master` → `main` 변환)

기존 로컬 작업 폴더(`inryeokssamuso`)나 worktree를 건드리지 않고, `/tmp` 임시 폴더에서 GitLab의 `master` 브랜치를 **`main`**으로 이름을 바꾼 뒤 통째로 올립니다. 맥 터미널에서 그대로 복사해 실행하세요.

```sh
git clone --bare https://lab.ssafy.com/seop0937/final-pjt.git /tmp/final-pjt-migrate.git
cd /tmp/final-pjt-migrate.git
git branch -m master main
git push --all https://github.com/seophohoho/inryeokssamuso.git
git push --tags https://github.com/seophohoho/inryeokssamuso.git
cd ~
rm -rf /tmp/final-pjt-migrate.git
```

> **참고 1 — 만약 `seophohoho/inryeokssamuso`에 이미 초기 README 커밋이 있어서 `[rejected] main -> main (non-fast-forward)` 오류가 난다면?**  
> 위 4번째 줄만 `git push --force --all https://github.com/seophohoho/inryeokssamuso.git`으로 실행하면 초기 README를 덮어쓰고 GitLab 이력 전체가 깔끔하게 올라갑니다.
>
> **참고 2 — 왜 `git push --mirror` 대신 `--all`과 `--tags`를 쓰나요?**  
> GitLab 저장소에는 Merge Request용 숨김 참조(`refs/merge-requests/*`)가 들어 있어서 `--mirror`를 쓰면 GitHub가 `deny updating a hidden ref` 오류를 뱉습니다. `--all`과 `--tags`를 쓰면 모든 브랜치와 태그, 전체 커밋 이력이 오류 없이 깨끗하게 옮겨집니다.

- GitHub 로그인 창(또는 비밀번호 입력)이 뜨면 브라우저 인증 또는 GitHub Personal Access Token으로 로그인합니다.
- 완료 후 [https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso)를 새로고침해서 **`dev`**와 **`main`** 브랜치, 커밋 히스토리가 모두 들어왔는지 확인합니다. (`master` 브랜치가 없어야 정상입니다!)

### 1-4. GitHub 기본 브랜치(`main`) 확인 및 팀원 초대하기

1. [https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso) 상단 탭에서 **`Settings`** → 좌측 **`General`** 클릭.
2. 중간의 **Default branch**가 **`main`**으로 되어 있는지 확인합니다. _(만약 `dev` 등 다른 브랜치로 되어 있다면 오른쪽 전환 아이콘(`⇄`)을 눌러 `main`으로 맞춥니다.)_
3. 팀원이 있다면 좌측 메뉴 **`Collaborators`** 클릭 → **`Add people`** → 팀원 GitHub 아이디 입력 → 초대 발송.

> **참고 (PR 올릴 때 1가지만 주의!)**: GitHub 기본 브랜치가 `main`이므로, 앞으로 기능 브랜치 PR(`feat/xxx → dev`)을 열 때 기본 선택된 `base: main`을 **`base: dev`**로 바꿔서 올려야 합니다. 반대로 배포 PR(`dev → main`)을 열 때는 기본값이 `main`이라 그대로 올리면 됩니다.

### 1-5. 내 컴퓨터 로컬 저장소의 `origin`을 GitHub로 바꾸고 로컬 `master` → `main` 정리하기

이제부터 `git push origin ...`을 치면 GitHub(`seophohoho/inryeokssamuso`)로 올라가도록 로컬 원격 주소를 바꾸고, 로컬의 옛날 `master` 브랜치 이름도 `main`으로 맞춥니다. 팀원 컴퓨터에서도 똑같이 실행해야 합니다.

```sh
cd /Users/ihoseob/Desktop/seophohoho/workspace/ssafy_/inryeokssamuso
git remote set-url origin https://github.com/seophohoho/inryeokssamuso.git
git branch -m master main
git fetch origin --prune
git branch -u origin/dev dev
git branch -u origin/main main
git remote -v
```

- 출력 결과에 `origin`이 `https://github.com/seophohoho/inryeokssamuso.git`으로 바뀌어 있으면 성공입니다.
- **참고**: 로컬에 있는 다른 worktree들도 같은 `.git` 설정을 공유하므로 위 명령어 한 번으로 전부 `origin`이 GitHub로 바뀝니다.

### 1-6. SSAFY GitLab (`https://lab.ssafy.com/seop0937/final-pjt`)에서 미러 수신 준비하기

지금 브라우저에 띄워 둔 **`https://lab.ssafy.com/seop0937/final-pjt`** 페이지에서 딱 두 가지만 설정합니다.

#### (1) Protected Branches(브랜치 보호) 풀기 & 기본 브랜치 확인 — **안 하면 미러링 100% 실패합니다**

GitLab은 기본적으로 `master`/`dev` 브랜치에 강제 푸시나 삭제(`--prune`)를 막아 두어서, 이걸 열어 주지 않으면 GitHub(`dev`, `main`)에서 미러링할 때 `pre-receive hook declined` 오류로 실패합니다.

1. `https://lab.ssafy.com/seop0937/final-pjt` 왼쪽 사이드바 맨 아래 **`Settings`** 클릭 → **`Repository`** 클릭.
2. **`Branch defaults`** 항목 오른쪽 **`Expand`** 클릭 → **Default branch**가 **`master`가 아닌지**(현재 `dev`) 확인합니다. _(기본 브랜치가 `master`로 묶여 있으면 첫 미러링 시 옛 `master`를 지우고 `main`으로 정리할 때 오류가 납니다. 첫 미러링이 끝나 `main`이 생성된 뒤에는 GitLab도 원하시면 `main`으로 바꾸셔도 됩니다.)_
3. 바로 아래 **`Protected branches`** 항목 오른쪽 **`Expand`** 버튼 클릭.
4. 보호된 브랜치 목록(`master`, `dev` 등)을 확인합니다.
   - **권장**: GitLab은 이제 읽기·미러 전용이므로, 각 브랜치 오른쪽의 **`Unprotect`** 버튼을 눌러 보호를 해제합니다. (팝업이 뜨면 **`Unprotect branch`** 클릭)
   - 이렇게 풀어 두면 첫 미러링 실행 시 GitLab의 옛 `master` 브랜치가 깔끔하게 정리되고 GitHub와 똑같이 `dev`·`main` 구성으로 맞춰집니다.
   - 만약 정책상 `Unprotect`를 못 한다면 **Allowed to push and merge**에 **`Maintainers`**(또는 본인 권한 포함)를 두고 오른쪽 **`Allowed to force push`** 토글을 **ON(파란색)**으로 켭니다.

#### (2) GitLab Access Token(비밀 열쇠) 발급하기

GitHub Actions가 내 대신 GitLab에 푸시할 수 있도록 전용 토큰을 만듭니다.

**방법 A — 프로젝트 전용 토큰 (가장 안전, 메뉴가 보이면 이 방법 사용)**

1. `https://lab.ssafy.com/seop0937/final-pjt` 왼쪽 사이드바 **`Settings`** → **`Access Tokens`** 클릭.
2. **`Add new token`** 버튼 클릭.
3. 아래처럼 입력합니다.
   - **Token name**: `github-actions-mirror`
   - **Expiration date**: 프로젝트 종료일 이후 넉넉한 날짜 (예: 6개월~1년 뒤)
   - **Select a role**: **`Maintainer`**
   - **Select scopes**: **`read_repository`** 와 **`write_repository`** 두 개만 체크
4. **`Create project access token`** 클릭.
5. 페이지 맨 위에 나타난 토큰 문자열(예: `glpat-...`) 오른쪽 복사 아이콘을 눌러 **메모장에 임시 복사**해 둡니다. _(페이지를 벗어나면 다시 볼 수 없습니다!)_

**방법 B — 개인 토큰 PAT (SSAFY GitLab 정책상 프로젝트 Access Tokens 메뉴가 안 보일 때)**

1. `lab.ssafy.com` 왼쪽 상단 **본인 프로필 아이콘** 클릭 → **`Edit profile`**(또는 **`Preferences`**) 클릭.
2. 왼쪽 사이드바에서 **`Access Tokens`** 클릭 → **`Add new token`** 클릭.
3. 아래처럼 입력합니다.
   - **Token name**: `github-final-pjt-mirror`
   - **Expiration date**: 프로젝트 종료일 이후 넉넉한 날짜
   - **Select scopes**: **`read_repository`**, **`write_repository`** 체크
4. **`Create personal access token`** 클릭 → 화면 상단 토큰 문자열 복사!

### 1-7. GitHub Secrets에 GitLab 토큰 등록하기

1. GitHub 저장소([https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso))로 이동합니다.
2. 상단 탭 **`Settings`** 클릭.
3. 왼쪽 사이드바 **Security** 섹션에서 **`Secrets and variables`** 클릭 → **`Actions`** 클릭.
4. **`Secrets`** 탭이 선택된 상태에서 초록색 **`New repository secret`** 버튼 클릭.
5. 아래 두 개의 Secret을 차례로 등록합니다.

| Name (대소문자 정확히) | Secret (값)                                               |
| ---------------------- | --------------------------------------------------------- |
| `GITLAB_MIRROR_TOKEN`  | 방금 SSAFY GitLab에서 복사한 토큰 (`glpat-...`)           |
| `GITLAB_REPO_URL`      | `lab.ssafy.com/seop0937/final-pjt.git` (`https://` 제외!) |

> 각 항목 입력 후 **`Add secret`** 버튼을 누릅니다.

### 1-8. GitHub → GitLab 자동 미러링 워크플로 추가 및 테스트

Phase 6에서 전체 워크플로를 한꺼번에 넣어도 되지만, **미러링만 먼저 테스트해 두면 마음이 편합니다.**  
저장소에 `.github/workflows/mirror-to-gitlab.yml` 파일을 아래 내용으로 추가합니다.

```yaml
name: mirror-to-gitlab

on:
  push:
    branches:
      - "**"
    tags:
      - "**"
  delete:
  workflow_dispatch:

concurrency:
  group: mirror-to-gitlab
  cancel-in-progress: false

permissions:
  contents: read

jobs:
  mirror:
    runs-on: ubuntu-latest
    steps:
      - name: Mirror all branches and tags to SSAFY GitLab
        env:
          GITHUB_TOKEN: ${{ github.token }}
          GITLAB_TOKEN: ${{ secrets.GITLAB_MIRROR_TOKEN }}
          GITLAB_REPO_URL: ${{ secrets.GITLAB_REPO_URL }}
        run: |
          git clone --bare "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" repo.git
          cd repo.git
          git push --prune --force "https://oauth2:${GITLAB_TOKEN}@${GITLAB_REPO_URL}" '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*'
```

#### 이 워크플로가 하는 일

- GitHub의 **어느 브랜치·태그에 push하든 즉시 실행**됩니다.
- GitHub에서 머지 후 **브랜치를 삭제(`delete`)해도 GitLab에서 똑같이 자동 삭제**됩니다(`--prune`).
- **`workflow_dispatch`**가 들어 있어, 필요하면 GitHub `Actions → mirror-to-gitlab → Run workflow` 버튼으로 언제든 수동 동기화할 수 있습니다.
- `git clone --bare` 후 `refs/heads/*`와 `refs/tags/*`만 정확히 밀어 넣으므로 GitHub의 숨김 PR 참조(`refs/pull/*`) 때문에 오류가 나지 않습니다.
- `cancel-in-progress: false`로 설정해 연달아 push해도 앞 미러링이 중간에 끊기지 않고 차례대로 완료됩니다.

#### 동작 확인 방법

1. 위 파일을 커밋해서 GitHub `dev`에 push합니다.
2. GitHub 상단 **`Actions`** 탭 클릭 → `mirror-to-gitlab` 실행이 초록색 체크(✅)로 끝나는지 확인합니다(보통 10~20초 소요).
3. 브라우저에 띄워 둔 `https://lab.ssafy.com/seop0937/final-pjt`를 새로고침(F5)해서 방금 GitHub에 올린 커밋이 똑같이 올라와 있는지 확인합니다!

> **만약 미러링이 실패한다면?**
>
> - `remote: GitLab: You are not allowed to force push code to a protected branch` → **1-6-(1)**에서 Protected branch 해제 또는 `Allowed to force push`를 켜세요.
> - `HTTP Basic: Access denied` → 토큰이 잘못 복사됐거나 `write_repository` 권한이 빠졌습니다. 토큰을 재발급해 `GITLAB_MIRROR_TOKEN`을 갱신하세요.
> - `Connection timed out` (만약 `lab.ssafy.com`이 GitHub Actions IP 대역을 차단하는 정책이 생겼을 경우) → Phase 6에서 Oracle 서버에 Self-Hosted Runner를 설치한 뒤, `runs-on: ubuntu-latest` 한 줄만 `runs-on: [self-hosted, linux, X64]`로 바꿔 테스트해 볼 수 있습니다.

---

## Phase 2. Oracle Cloud 무료 서버(Always Free) 생성 및 방화벽 설정

### 2-1. Oracle Cloud 가입 시 절대 실수하면 안 되는 1가지

1. [https://www.oracle.com/kr/cloud/free/](https://www.oracle.com/kr/cloud/free/)에 접속해 **`무료로 시작하기(Start for free)`** 클릭.
2. 이름, 이메일, 국가(`South Korea`)를 입력해 이메일 인증을 완료합니다.
3. **Cloud Account Name** 입력 후 **Customer type**을 **`Individual`**로 선택하고, **Home Region(홈 리전)** 선택 단계에서:
   - **`일본 중부(오사카)` (`Japan Central (Osaka)`, `ap-osaka-1`)**을 선택합니다! _(현재 서울 리전이 신규 무료 가입에서 제외되어 있어, 한국과 가장 가깝고 Ampere A1 무료를 지원하는 오사카 리전을 사용합니다.)_
   - **절대 `대한민국 북부(춘천)` (`South Korea North (Chuncheon)`)은 선택하지 마세요!**  
     _(Oracle 공식 정책상 춘천 리전은 Always Free Ampere A1 무료 ARM 서버 생성 대상에서 제외되어 한도가 `0`으로 잡힙니다. 홈 리전은 가입 후 절대 바꿀 수 없습니다!)_
4. 주소(영문)와 해외 결제 가능 카드(Visa/Mastercard 체크·신용카드)를 등록합니다.
   - 카드 유효성 확인을 위해 약 1~2달러 상당이 가승인되었다가 즉시 취소되며, Always Free 한도 안에서는 **1원도 청구되지 않습니다**.
   - **꿀팁**: 무료 체험(30일 $300 크레딧) 기간이 끝나더라도 `Always Free` 배지가 붙은 자원만 쓰면 영구 무료입니다.

### 2-2. 오사카 리전 AMD x86_64 서버(`VM.Standard.E5.Flex`) 인스턴스 만들기 (완료 기준)

오사카 리전(`ap-osaka-1`)의 무료 `A1.Flex` 재고 부족으로, Pay-As-You-Go 전환 시 그대로 유지되는 **30일 무료 크레딧(SGD 400, 2027-01-19 만료)**을 활용해 **AMD `VM.Standard.E5.Flex` (x86_64)** 인스턴스를 생성합니다.

> **크레딧 만료 관리 필수**: 부트 볼륨(120 GB)·고정 IP·Object Storage(20 GB)·트래픽(10 TB)은 영구 무료(`Always Free`)이지만, `E5.Flex` 컴퓨트 비용(월 약 SGD 90)은 **2027-01-19까지** SGD 400 크레딧에서 차감(실제 청구 $0)됩니다. **2027-01-17 캘린더 알람**을 설정해 두고 만료 전 `Terminate`하거나 무료 `A1.Flex`로 이전하세요.

1. Oracle Cloud 콘솔([https://cloud.oracle.com](https://cloud.oracle.com))에 로그인합니다.
2. 왼쪽 상단 **햄버거 메뉴(`☰`)** 클릭 → **`Compute`** → **`Instances`** 클릭.
3. 파란색 **`Create instance`** 버튼 클릭.
4. 마법사 단계별로 아래 항목을 순서대로 설정합니다.
   - **1단계 (Basic / Image and shape)**:
     - **Name**: `insa-prod` (원하는 이름)
     - **Create in compartment**: 기본값 `(root)` 그대로 두기
     - **Placement**: 기본값(AD-1) 그대로 두기
     - **Image** 변경 (`Change image`): **`Canonical Ubuntu`** → **`Canonical Ubuntu 24.04`** (Minimal 아닌 일반 x86_64 버전) 선택 → **`Select image`** 클릭.
     - **Shape** 변경 (`Change shape`):
       - **Instance type**: `Virtual machine`
       - **Shape series**: **`AMD`** 클릭
       - 목록에서 **`VM.Standard.E5.Flex`** 체크
       - 슬라이더/입력란 조정: **Number of OCPUs = `2` (4 vCPU)**, **Memory (GB) = `16`** (12~24 GB 모두 30일 무료 크레딧 범위 이내)
       - **Enable burstable performance**: OFF
       - **`Select shape`** 클릭.
   - **2단계 (Security)**:
     - **`Shielded instance`**: 기본값 **OFF** 그대로 두고 **`Next`** 클릭.
   - **3단계 (Networking)**:
     - **VNIC name**: 비워 두어도 됨 (선택)
     - **Primary network**: **`Create new virtual cloud network`** 선택 (이름·CIDR은 기본값 유지)
     - **Subnet**: **`Create new public subnet`** 선택 (반드시 `public subnet`!)
     - **Private IPv4 address**: 기본값 **`Automatically assign private IPv4 address`** 그대로 유지
     - **Public IPv4 address assignment**: 새 마법사 UI에서 비활성화(회색)로 보여도 괜찮습니다. 바로 다음 2-3단계에서 무료 고정 IP(`Reserved public IP`)를 직접 붙입니다.
     - **IPv6 address assignment**: **OFF** 그대로 두기
     - **Add SSH keys**: **`Generate a key pair for me`** 선택 후 **`Download private key`**와 **`Download public key`** 버튼을 **둘 다** 클릭해 내 맥북에 저장!  
       _(이 개인키 `.key` 파일을 잃어버리면 서버에 SSH 접속을 못 합니다! 백업 필수!)_
   - **4단계 (Storage / Boot volume)**:
     - **`Specify a custom boot volume size`** 체크!
     - **Boot volume size (GB)**: **`120`** 입력, **VPU**: **`10`** (`Balanced`, Always Free 200 GB 무료 한도 이내)
5. 맨 아래 **`Create`** 버튼 클릭!
6. 1~2분 뒤 상태 아이콘이 초록색 **`RUNNING`**으로 바뀌면 인스턴스 생성 완료입니다!

### 2-3. 고정 공인 IP (Reserved Public IP, 무료)로 바꾸기

기본 할당되는 임시(Ephemeral) IP 대신 **고정(Reserved) IP**로 연결해 두면 서버를 재구성해도 IP가 바뀌지 않아 DNS 설정이 영구적으로 유지됩니다. (Oracle Cloud는 Reserved Public IP도 **완전 무료**입니다.)

1. 방금 만든 `insa-prod` 인스턴스 상세 페이지에서 아래로 스크롤 → 왼쪽 **Resources** 메뉴의 **`Attached VNICs`** 클릭.
2. 목록의 기본 VNIC 이름 클릭 → 왼쪽 **Resources** 메뉴의 **`IPv4 Addresses`** 클릭.
3. 기존 IP 오른쪽 점 세 개(`⋮`) 클릭 → **`Edit`** 클릭.
4. **Public IP Type**을 **`No public IP`**로 선택 → **`Update`** 클릭 (잠시 기존 임시 IP 해제).
5. 다시 점 세 개(`⋮`) 클릭 → **`Edit`** 클릭.
6. **Public IP Type**에서 **`Reserved public IP`** 선택 → **`Create new reserved public IP`** 선택 → 이름에 `insa-prod-ip` 입력 → **`Update`** 클릭.
7. 새로 발급된 **Public IPv4 Address**(예: `158.180.xxx.xxx`)를 메모해 둡니다! (이후 Phase 3에서 Cloudflare에 입력할 주소입니다.)

### 2-4. 1겹 방화벽: Oracle VCN Security List에서 포트 80, 443 열기

Oracle Cloud는 기본적으로 SSH(22)만 열려 있고 HTTP(80), HTTPS(443)가 막혀 있습니다.

1. `insa-prod` 인스턴스 상세 페이지의 **Instance information**에서 **Subnet** 링크(파란 글씨) 클릭.
2. 서브넷 페이지 아래 **Security Lists** 목록에서 **`Default Security List for vcn-...`** 클릭.
3. 왼쪽 **Resources**에서 **`Ingress Rules`** 확인 → **`Add Ingress Rules`** 버튼 클릭.
4. 아래 규칙 **2개**를 추가합니다. (`+ Another Ingress Rule` 버튼을 누르면 한 번에 2개 입력 가능)
   - **규칙 1 (HTTP — Certbot 인증서 발급 및 HTTPS 리다이렉트용)**:
     - **Stateless**: 체크 해제
     - **Source Type**: `CIDR`
     - **Source CIDR**: `0.0.0.0/0`
     - **IP Protocol**: `TCP`
     - **Source Port Range**: 비워 둠
     - **Destination Port Range**: `80`
     - **Description**: `Allow HTTP`
   - **규칙 2 (HTTPS — 서비스 접속용)**:
     - **Stateless**: 체크 해제
     - **Source Type**: `CIDR`
     - **Source CIDR**: `0.0.0.0/0`
     - **IP Protocol**: `TCP`
     - **Source Port Range**: 비워 둠
     - **Destination Port Range**: `443`
     - **Description**: `Allow HTTPS`
5. 파란색 **`Add Ingress Rules`** 클릭.
6. **(보안 강력 권장) 기존 SSH 22번 규칙 제한하기**:
   - 목록에 이미 있는 `Destination Port Range: 22` 규칙 오른쪽 점 세 개(`⋮`) → **`Edit`** 클릭.
   - **Source CIDR**를 `0.0.0.0/0` 대신 **`<내 공인 IP>/32`** (네이버에 `내 아이피` 검색해서 나오는 IP 뒤에 `/32` 붙임, 예: `121.135.xxx.xxx/32`)로 제한합니다.
   - _(Self-Hosted Runner를 쓰므로 GitHub Actions 때문에 22번을 전 세계에 열어 둘 필요가 없습니다! 집/SSAFY 등 장소가 바뀔 때만 여기서 내 IP를 추가하면 됩니다.)_
7. **절대 열지 말아야 할 포트**: `9200`(Elasticsearch), `8090`(Airflow), `15432`/`5432`(PostgreSQL), `8000`(Django), `2567`(Colyseus). 이들은 오직 서버 내부와 SSH 터널로만 접근합니다.

### 2-5. 내 맥북에서 첫 SSH 접속 테스트

맥 터미널에서 아까 다운로드한 개인키 권한을 설정하고 접속합니다.

```sh
mkdir -p ~/.ssh
mv ~/Downloads/ssh-key-*.key ~/.ssh/inryeokssamuso-oci.key
chmod 400 ~/.ssh/inryeokssamuso-oci.key
ssh -i ~/.ssh/inryeokssamuso-oci.key ubuntu@<서버_고정_IP>
```

- `Are you sure you want to continue connecting (yes/no/[fingerprint])?` 가 뜨면 `yes` 입력 후 엔터.
- `ubuntu@insa-prod:~$` 프롬프트가 뜨면 서버 접속 성공입니다!

---

## Phase 3. Namecheap 도메인 구매 + Cloudflare 연결

### 3-1. Namecheap에서 도메인 구매하기 (클릭 순서)

1. [https://www.namecheap.com](https://www.namecheap.com)에 접속해 회원가입 및 로그인합니다.
2. 메인 검색창에 원하는 도메인 이름 입력 (예: `inryeokssamuso.com`, `ssamuso.dev`, `ssamuso.site` 등 — `.com`은 연 ~$10~$13, `.site`/`.xyz`/`.store` 등은 첫해 $2~$3로 저렴합니다. 단, **`.dev`는 HSTS 강제 도메인**이라 HTTPS가 완벽할 때만 열리므로, 첫 배포 연습이 편한 `.com`/`.kr`/`.site`/`.xyz` 등을 추천합니다).
3. 마음에 드는 도메인 옆 **`Add to cart`** 클릭 → 오른쪽 하단 **`Checkout`** 클릭.
4. 장바구니 화면에서 **불필요한 유료 옵션이 붙지 않았는지 확인**합니다.
   - **Domain Privacy (WhoisGuard)**: **무료(Free Forever)**이므로 **ON** 유지 (내 개인정보 보호).
   - **Auto-Renew**: 1년만 쓸 거라면 **OFF**로 꺼 두면 내년 자동 결제 방지!
   - **PremiumDNS, Web Hosting, PositiveSSL, VPN 등 추가 상품**: **전부 체크 해제!** (DNS와 SSL은 Cloudflare + Let's Encrypt로 무료 사용합니다.)
5. **`Confirm Order`** 클릭 → 카드 또는 PayPal로 결제 완료.

### 3-2. Cloudflare에 도메인 등록하고 네임서버 2개 받기 (클릭 순서)

1. [https://dash.cloudflare.com](https://dash.cloudflare.com)에 접속해 회원가입 및 로그인합니다.
2. 대시보드 우측 상단 **`+ Add`** → **`Connect a domain`** (또는 메인 화면의 **`Add a domain`** / **`Onboard a domain`**) 클릭.
3. **Enter an existing domain** 입력란에 방금 산 도메인을 `https://`나 `www.` 없이 순수 도메인만 입력 (예: `inryeokssamuso.com`) → **`Continue`** 클릭.
4. 요금제 선택 화면에서 맨 아래 **`Free ($0)`** 플랜 클릭 → **`Continue`** 클릭.
5. DNS 스캔 화면이 나오면 기본으로 잡힌 Namecheap 주차(Parking)용 레코드들은 나중에 정리할 수 있으므로 일단 **`Continue to activation`**(또는 **`Continue`**) 클릭.
6. 화면에 **Cloudflare가 배정한 네임서버 2개**가 나타납니다. (예시: `ada.ns.cloudflare.com`, `bob.ns.cloudflare.com`)
   - **이 창을 닫지 말고** 두 주소를 복사해 둡니다.

### 3-3. Namecheap 네임서버를 Cloudflare 것으로 변경하기 (클릭 순서)

1. 다시 Namecheap 대시보드로 돌아옵니다.
2. 왼쪽 사이드바에서 **`Domain List`** 클릭.
3. 구매한 도메인 오른쪽의 **`Manage`** 버튼 클릭.
4. **Domain** 탭에서 아래로 내려 **`NAMESERVERS`** 항목을 찾습니다.
5. 드롭다운 메뉴(`Namecheap BasicDNS`)를 클릭해 **`Custom DNS`**로 변경합니다.
6. 나타난 입력칸 2개에 방금 Cloudflare에서 복사한 네임서버 2개를 각각 붙여넣습니다. (앞뒤 공백이 들어가지 않게 주의!)
   - Nameserver 1: `xxx.ns.cloudflare.com`
   - Nameserver 2: `yyy.ns.cloudflare.com`
7. 입력칸 오른쪽 위의 **초록색 체크 아이콘(`✓`)**을 반드시 클릭해 저장합니다! _(안 누르면 저장되지 않습니다!)_

### 3-4. Cloudflare 활성화 확인 및 DNS `A` 레코드 연결하기

1. Cloudflare 창으로 돌아와 **`Check nameservers now`** (또는 **`Continue`**) 버튼 클릭.
2. 보통 **5분~30분**(최대 24시간) 내에 이메일이 오고, Cloudflare 대시보드에서 도메인 상태가 초록색 **`Active`**로 바뀝니다.
3. Cloudflare 왼쪽 메뉴에서 **`DNS`** → **`Records`** 클릭.
4. 기존 Namecheap 기본 주차 레코드(`parkingpage...`, `A` 레코드 등)가 남아 있다면 오른쪽 **`Edit → Delete`**로 모두 지웁니다.
5. 파란색 **`Add record`** 버튼 클릭 후 아래 레코드를 추가합니다.
   - **Type**: `A`
   - **Name**: `@` _(루트 도메인 `inryeokssamuso.com`을 뜻합니다. 만약 `app.inryeokssamuso.com`처럼 서브도메인을 쓰고 싶다면 `app`을 입력합니다.)_
   - **IPv4 address**: Phase 2-3에서 받은 **Oracle 서버 고정 IP** (예: `158.180.xxx.xxx`)
   - **Proxy status**: **처음에는 반드시 토글을 꺼서 `DNS only` (회색 구름 ⚪)로 설정!!**
     > **왜 처음엔 꼭 회색 구름이어야 하나요?**  
     > Phase 7에서 Let's Encrypt 인증서를 발급할 때 `certbot`이 `http://<도메인>/.well-known/acme-challenge/...`로 직접 접속해 본인 서버인지 검증합니다. 처음부터 주황 구름을 켜면 Cloudflare 기본 설정(`Flexible` SSL 등)과 충돌해 인증서 발급이 실패하거나 무한 리다이렉트(`ERR_TOO_MANY_REDIRECTS`)가 발생합니다. **먼저 회색 구름으로 HTTPS와 메타버스까지 완벽히 검증한 뒤, Phase 8에서 원하면 주황 구름(프록시 ON)으로 안전하게 전환**합니다!
   - **TTL**: `Auto`
   - **`Save`** 클릭.
6. 내 맥북 터미널에서 도메인이 Oracle IP를 제대로 가리키는지 확인합니다.

   ```sh
   dig +short <내_도메인>
   ```

   - 출력 결과에 **Oracle 서버 고정 IP**가 정확히 나오면 DNS 연결 완료입니다!

---

## Phase 4. Oracle 서버 초기 세팅 및 DB 백업 저장소(OCI Object Storage) 준비

Phase 2-5에서 접속한 Oracle 서버 SSH 터미널(`ubuntu@insa-prod:~$`)에서 순서대로 실행합니다.

### 4-1. 2겹 방화벽: Ubuntu 내부 `iptables`에서 80, 443 열기 (Docker 설치 전에 실행!)

Oracle Cloud의 Ubuntu 24.04 이미지는 OS 내부에 `iptables` 차단 규칙이 기본 적용되어 있어, Oracle 웹 콘솔에서 포트를 열었더라도 여기서 안 열면 접속이 타임아웃됩니다.

```sh
sudo iptables -I INPUT 1 -p tcp -m multiport --dports 80,443 -j ACCEPT
sudo netfilter-persistent save
sudo iptables -L INPUT -n --line-numbers | head -n 15
```

- 만약 `netfilter-persistent: command not found`가 뜨면 `sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent`를 먼저 설치한 뒤 `sudo netfilter-persistent save`를 다시 실행합니다.

- 만약 `ufw`가 켜져 있는지 확인해 보고, `inactive`가 아니라 `active`라면 아래도 함께 실행합니다.
  ```sh
  sudo ufw status
  # Status: active 로 나올 때만 아래 실행
  # sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
  ```

### 4-2. 시스템 업데이트 + Swap 4 GB 추가 + Elasticsearch 커널 설정

16 GB RAM에서 12개 컨테이너가 동시에 기동하거나 대량 색인·AI 추천이 몰릴 때 OOM(메모리 부족 강제 종료)을 막기 위해 4 GB 스왑을 추가하고, Elasticsearch 필수 커널 파라미터를 영구 설정합니다.

```sh
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y ca-certificates curl gnupg git openssl

# 4GB 스왑 파일 생성 (OOM 안전망)
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h

# Elasticsearch 필수 커널 설정 (영구 적용)
sudo sysctl -w vm.max_map_count=262144
echo 'vm.max_map_count=262144' | sudo tee /etc/sysctl.d/99-elasticsearch.conf
sudo sysctl --system
```

### 4-3. Docker Engine & Docker Compose v2 공식 설치

```sh
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo docker --version
sudo docker compose version
```

### 4-4. 배포·러너 전용 계정(`deployer`)과 배포 폴더(`/srv/insa`) 만들기

운영 파일과 Self-Hosted Runner를 일반 관리 계정(`ubuntu`)과 분리해 깔끔하게 관리합니다.

```sh
sudo adduser --disabled-password --gecos "" deployer
sudo usermod -aG docker deployer
sudo usermod -aG docker ubuntu
sudo mkdir -p /srv/insa
sudo chown -R deployer:deployer /srv/insa
```

### 4-5. DB 자동 백업용 OCI Object Storage 준비 (무료 20 GB, 클릭 순서)

Airflow의 `database_backup` DAG가 6시간마다 PostgreSQL `app` DB를 덤프해 Oracle Object Storage 비공개 버킷에 자동 백업하고, 7일 지난 백업은 자동으로 지우도록 설정합니다.

#### (1) 비공개 버킷 만들기

1. Oracle Cloud 콘솔 왼쪽 상단 **`☰`** → **`Storage`** → **`Object Storage & Archive Storage`** → **`Buckets`** 클릭.
2. 파란색 **`Create Bucket`** 버튼 클릭.
   - **Bucket Name**: `inryeokssamuso-db-backups`
   - **Default Storage Tier**: **`Standard`** (Always Free 20 GB 포함 대상 — Archive로 바꾸면 최소 보관 기간 과금 주의!)
   - **Enable Auto-Tiering**: **체크 해제**
   - **Enable Object Versioning**: **체크 해제**
   - **Visibility**: 기본값(**Private**) 유지
3. **`Create`** 클릭.
4. 생성된 `inryeokssamuso-db-backups` 버킷 이름을 클릭해 상세 페이지로 들어가, 상단 **Namespace** 문자열(예: `ax12bc34defg`)을 메모해 둡니다!

#### (2) S3 호환 액세스 키(Customer Secret Key) 발급

1. Oracle Cloud 콘솔 오른쪽 상단 **사람(프로필) 아이콘** 클릭 → **`My profile`** (또는 본인 사용자 이름) 클릭.
2. 왼쪽 **Resources** 메뉴에서 **`Customer secret keys`** 클릭.
3. **`Generate secret key`** 버튼 클릭 → Name에 `insa-backup-key` 입력 → **`Generate secret key`** 클릭.
4. 팝업에 뜨는 **Secret Key**를 즉시 복사해 메모합니다! _(창을 닫으면 다시 볼 수 없습니다!)_
5. 창을 닫은 뒤 목록에 표시되는 **Access Key** 문자열도 함께 복사해 메모합니다.

#### (3) 7일 지난 백업 자동 삭제 정책(IAM Policy + Lifecycle Rule)

1. 왼쪽 상단 **`☰`** → **`Identity & Security`** → **`Policies`** 클릭 → **`Create Policy`** 클릭.
   - **Name**: `insa-objectstorage-lifecycle`
   - **Description**: `Allow Object Storage lifecycle deletion`
   - **Policy Builder**에서 **`Show manual editor`** 토글 ON → 아래 한 줄 붙여넣기 (`<구획이름>`은 루트 구획이면 `tenancy`로 변경 가능):
     ```text
     Allow service objectstorage-ap-osaka-1 to manage object-family in tenancy
     ```
   - **`Create`** 클릭.
2. 다시 **`☰` → `Storage` → `Buckets` → `inryeokssamuso-db-backups`** 클릭.
3. 왼쪽 **Resources** 메뉴에서 **`Lifecycle Policy Rules`** 클릭 → **`Create Rule`** 클릭.
   - **Name**: `delete-after-7-days`
   - **Target**: `Objects`
   - **Lifecycle Action**: **`Delete`**
   - **Number of Days**: **`7`**
   - **`Create`** 클릭.

> 이로써 S3 호환 엔드포인트는 `https://<네임스페이스>.compat.objectstorage.ap-osaka-1.oraclecloud.com`, 리전은 `ap-osaka-1`, 버킷은 `inryeokssamuso-db-backups`가 됩니다.

---

## Phase 5. 외부 서비스 운영 연동 설정 (도메인 기준)

서버 `.env`를 채우기 전에 도메인이 필요한 외부 서비스들을 모두 준비합니다.

### 5-1. 운영용 GitHub OAuth App 만들기 (클릭 순서)

로컬 개발용 OAuth App(`http://localhost:8000/...`)과 **별도로** 운영 도메인 전용 OAuth App을 하나 새로 만듭니다.

1. [https://github.com](https://github.com) 로그인 → 오른쪽 상단 **프로필 아이콘** 클릭 → **`Settings`** 클릭.
2. 왼쪽 사이드바 맨 아래 **`Developer settings`** 클릭 → **`OAuth Apps`** 클릭 → **`New OAuth App`** 클릭.
3. 아래처럼 입력합니다.
   - **Application name**: `인력싸무소 (Production)`
   - **Homepage URL**: `https://<내_도메인>` (예: `https://inryeokssamuso.com`)
   - **Authorization callback URL**: **`https://<내_도메인>/github/connected`** _(오타 주의! 경로가 1글자라도 다르면 GitHub 연동이 실패합니다.)_
4. **`Register application`** 클릭.
5. 생성된 페이지에서 **`Client ID`** 복사.
6. **`Generate a new client secret`** 클릭 → 생성된 **`Client secret`** 즉시 복사.

### 5-2. GitHub 공개 활동 수집용 개인 토큰(`GITHUB_TOKEN`) 만들기

Airflow가 교육생 GitHub 잔디·저장소 정보를 수집할 때 API 호출 한도(Rate Limit)를 높이기 위해 사용합니다.

1. GitHub 오른쪽 상단 프로필 → **`Settings`** → **`Developer settings`** → **`Personal access tokens`** → **`Tokens (classic)`** 클릭.
2. **`Generate new token`** → **`Generate new token (classic)`** 클릭.
   - **Note**: `insa-prod-collector`
   - **Expiration**: 90일 또는 No expiration
   - **Select scopes**: **아무것도 체크하지 않음!** (공개 정보 조회용)
3. **`Generate token`** 클릭 → `ghp_...` 토큰 복사.

### 5-3. SSAFY Mattermost 슬래시 커맨드 & 웹훅 등록

자세한 동작 원리는 [MATTERMOST_AUTH.md](MATTERMOST_AUTH.md)에도 정리되어 있습니다.

1. **슬래시 커맨드 (회원가입·비밀번호 재설정 본인 인증용)**:
   - SSAFY Mattermost 좌측 상단 메뉴(격자 아이콘) → **`통합(Integrations)`** → **`슬래시 커맨드(Slash Commands)`** → **`슬래시 커맨드 추가(Add Slash Command)`** 클릭.
   - **Title**: `인력싸무소 인증`
   - **Command Trigger Word**: `인력싸무소` (`/` 없이 입력)
   - **Request URL**: **`https://<내_도메인>/api/v1/auth/mattermost/slash`**
   - **Request Method**: **`POST`**
   - **Autocomplete**: 켜기 (힌트: `<6자리 인증 코드>`)
   - **`저장(Save)`** 클릭 → 화면에 나오는 **`Token`** 복사! → `.env`의 `MATTERMOST_SLASH_TOKEN`에 사용.
2. **수신 웹훅 (팀 연락 DM 알림용)**:
   - SSAFY Mattermost **`통합(Integrations)`** → **`수신 웹훅(Incoming Webhooks)`**에서 기존 웹훅 URL 또는 새 웹훅 URL 복사 → `.env`의 `MATTERMOST_WEBHOOK_URL`에 사용.

### 5-4. AI API 키 준비하기

| 키                  | 쓰는 곳                              | 발급                                                                             |
| ------------------- | ------------------------------------ | -------------------------------------------------------------------------------- |
| `ANTHROPIC_API_KEY` | 공고 분류, 추천 이유, 안내원         | [platform.claude.com](https://platform.claude.com/settings/keys)                 |
| `OPENAI_API_KEY`    | 임베딩(추천·검색), 안내원 위험 점수  | [platform.openai.com](https://platform.openai.com/api-keys)                      |

Oracle 서버 SSH 터미널에서 두 키를 확인합니다. 둘 다 `200`이면 됩니다.

```sh
curl -s -o /dev/null -w "%{http_code}\n" https://api.anthropic.com/v1/models -H "x-api-key: <내_ANTHROPIC_API_KEY>" -H "anthropic-version: 2023-06-01"
curl -s -o /dev/null -w "%{http_code}\n" https://api.openai.com/v1/models -H "Authorization: Bearer <내_OPENAI_API_KEY>"
```

### 5-5. Oracle 서버에 운영 `.env` 파일 만들기

이제 준비한 값들을 Oracle 서버의 `/srv/insa/.env`에 넣습니다. 먼저 SSH 터미널에서 보안 랜덤 키들이 자동 채워진 초안을 만듭니다.

```sh
sudo -u deployer sh -eu <<'EOF'
cat > /srv/insa/.env <<ENVEOF
DOMAIN=inryeokssamuso.com
CERTBOT_EMAIL=여기에_내_이메일_입력
IMAGE_REPO=ghcr.io/seophohoho/inryeokssamuso
IMAGE_TAG=
GUNICORN_WORKERS=3
ES_HEAP=1g

POSTGRES_DB=app
POSTGRES_USER=app
POSTGRES_PASSWORD=$(openssl rand -hex 24)

DJANGO_SECRET_KEY=$(openssl rand -hex 32)
INTERNAL_API_KEY=$(openssl rand -hex 32)
REALTIME_TICKET_SECRET=$(openssl rand -hex 32)
AIRFLOW_JWT_SECRET=$(openssl rand -hex 32)
AIRFLOW_FERNET_KEY=$(openssl rand -base64 32 | tr '+/' '-_')
GITHUB_TOKEN_ENCRYPTION_KEY=$(openssl rand -base64 32 | tr '+/' '-_')

GITHUB_TOKEN=여기에_5-2_PAT_입력
GITHUB_OAUTH_CLIENT_ID=여기에_5-1_Client_ID_입력
GITHUB_OAUTH_CLIENT_SECRET=여기에_5-1_Client_Secret_입력
GITHUB_OAUTH_REDIRECT_URI=https://inryeokssamuso.com/github/connected

MATTERMOST_WEBHOOK_URL=여기에_5-3_웹훅URL_입력
MATTERMOST_SLASH_TOKEN=여기에_5-3_슬래시토큰_입력
MATTERMOST_SLASH_COMMAND=/인력싸무소

ANTHROPIC_API_KEY=여기에_5-4_Anthropic_키_입력
OPENAI_API_KEY=여기에_5-4_OpenAI_키_입력

GRAFANA_DB_PASSWORD=$(openssl rand -hex 32)
TELEGRAM_BOT_TOKEN=여기에_텔레그램_봇토큰_입력
TELEGRAM_CHAT_ID=여기에_텔레그램_대화방번호_입력

BACKUP_S3_ENDPOINT=https://여기에_네임스페이스.compat.objectstorage.ap-osaka-1.oraclecloud.com
BACKUP_S3_REGION=ap-osaka-1
BACKUP_S3_BUCKET=inryeokssamuso-db-backups
BACKUP_S3_ACCESS_KEY=여기에_4-5_Access_Key_입력
BACKUP_S3_SECRET_KEY=여기에_4-5_Secret_Key_입력
ENVEOF
chmod 600 /srv/insa/.env
EOF
```

이제 편집기로 열어 `여기에_...` 부분만 실제 값으로 채우고 저장합니다. (`Ctrl+O` → `Enter` → `Ctrl+X`)

```sh
sudo -u deployer nano /srv/insa/.env
```

> 텔레그램 값 2개는 [ALERT_SETUP.md](ALERT_SETUP.md) 1~2번대로 얻습니다. 텔레그램 값이나 `GRAFANA_DB_PASSWORD`가 비어 있으면 배포가 멈춥니다.

> **매우 중요 — `.env` 백업하기!**  
> `/srv/insa/.env`는 Git에도 올라가지 않고 DB 백업 버킷에도 올라가지 않습니다. 특히 `GITHUB_TOKEN_ENCRYPTION_KEY`와 `POSTGRES_PASSWORD`를 잃어버리면 백업 파일을 복원해도 암호화된 토큰을 풀 수 없습니다. 작성 완료 후 `.env` 사본을 본인 PC의 비밀번호 관리자나 암호화 메모에 따로 보관해 두세요!

---

## Phase 6. 코드 반영 · GitHub Actions CI/CD · Self-Hosted Runner 설치

### 6-1. 운영 배포 코드 준비 (`dev`에 반영할 변경 사항)

로컬에 이미 만들어 둔 `feat/deploy-cicd` 브랜치의 작업물을 기반으로, **GitHub 메인 + SSAFY GitLab 자동 미러링** 구조에 맞게 정리해서 GitHub `dev`에 PR로 머지합니다.

#### 반영해야 할 파일 6가지

1. **`docker-compose.prod.yml` 보강** (`feat/deploy-cicd`에 이미 구현됨):
   - `x-api`, `x-airflow`에 `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` 전달 추가
   - `x-airflow`에 `BACKUP_S3_*` 5개 변수 전달 추가
   - 모든 서비스에 로그 로테이션(`max-size: "200m"`, `max-file: "5"`) 추가
   - `DOCKERHUB_REPO` → `IMAGE_REPO`로 이름 통일 (`scripts/deploy/build-images.sh`, `.env.example` 포함)
2. **DB 정기 백업 DAG 추가** (`feat/deploy-cicd`에 이미 구현됨):
   - `src/pipeline/backups/database.py`, `src/pipeline/dags/database_backup.py`, `src/pipeline/requirements.txt`(`boto3`), 단위 테스트
3. **`.github/workflows/mirror-to-gitlab.yml` 신규 추가** (Phase 1-8의 YAML 사용)
4. **`.github/workflows/ci.yml` 추가** (`feat/deploy-cicd` 기반 + PR 중복 실행 방지와 `concurrency` 적용):

   ```yaml
   name: ci

   on:
     push:
       branches:
         - dev
     pull_request:
       branches:
         - dev
         - main
     workflow_call:

   concurrency:
     group: ci-${{ github.workflow }}-${{ github.head_ref || github.ref }}
     cancel-in-progress: true

   permissions:
     contents: read

   env:
     COREPACK_ENABLE_DOWNLOAD_PROMPT: "0"

   jobs:
     api:
       runs-on: ubuntu-24.04
       services:
         postgres:
           image: postgres:17
           env:
             POSTGRES_DB: app
             POSTGRES_USER: app
             POSTGRES_PASSWORD: ci-only-postgres-password
           ports:
             - 5432:5432
           options: >-
             --health-cmd "pg_isready -h 127.0.0.1 -U app"
             --health-interval 5s
             --health-timeout 3s
             --health-retries 20
       env:
         POSTGRES_DB: app
         POSTGRES_USER: app
         POSTGRES_PASSWORD: ci-only-postgres-password
         POSTGRES_HOST: localhost
         ELASTICSEARCH_URL: http://localhost:9200
         DJANGO_SECRET_KEY: ci-only-django-secret-key-0123456789
         INTERNAL_API_KEY: ci-only-internal-api-key-0123456789
         REALTIME_TICKET_SECRET: ci-only-realtime-ticket-secret-0123456789
       defaults:
         run:
           working-directory: src/api
       steps:
         - uses: actions/checkout@v7
         - uses: actions/setup-python@v7
           with:
             python-version: "3.12"
         - run: pip install -r requirements.txt
         - run: python manage.py check
         - run: python manage.py test

     client:
       runs-on: ubuntu-24.04
       defaults:
         run:
           working-directory: src/client
       steps:
         - uses: actions/checkout@v7
         - uses: actions/setup-node@v7
           with:
             node-version: "24"
         - run: corepack enable
         - run: pnpm install --frozen-lockfile
         - run: pnpm typecheck

     realtime:
       runs-on: ubuntu-24.04
       defaults:
         run:
           working-directory: src/realtime
       steps:
         - uses: actions/checkout@v7
         - uses: actions/setup-node@v7
           with:
             node-version: "24"
         - run: corepack enable
         - run: pnpm install --frozen-lockfile
         - run: pnpm typecheck
         - run: pnpm test

     pipeline:
       runs-on: ubuntu-24.04
       steps:
         - uses: actions/checkout@v7
         - run: docker build -t pipeline-test -f src/pipeline/Dockerfile src
         - run: >-
             docker run --rm
             -v "$PWD:/repo:ro"
             -w /repo/src/pipeline
             -e PYTHONPATH=/repo/src/pipeline
             -e PYTHONDONTWRITEBYTECODE=1
             --entrypoint python
             pipeline-test -m unittest discover -s tests -t .
   ```

5. **`.github/workflows/deploy.yml` 추가** (`feat/deploy-cicd`의 `master` 3군데를 모두 **`main`**으로 변경!):

   ```yaml
   name: deploy

   on:
     push:
       branches:
         - main

   permissions:
     contents: read

   jobs:
     checks:
       uses: ./.github/workflows/ci.yml

     build:
       needs: checks
       runs-on: ubuntu-24.04
       permissions:
         contents: read
         packages: write
       outputs:
         tag: ${{ steps.image.outputs.tag }}
         latest: ${{ steps.head.outputs.latest }}
       steps:
         - uses: actions/checkout@v7
         - id: image
           run: |
             echo "repo=ghcr.io/${GITHUB_REPOSITORY,,}" >> "$GITHUB_OUTPUT"
             echo "tag=${GITHUB_SHA::7}" >> "$GITHUB_OUTPUT"
         - run: echo "$TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
           env:
             TOKEN: ${{ github.token }}
         - run: sh scripts/deploy/build-images.sh push
           env:
             IMAGE_REPO: ${{ steps.image.outputs.repo }}
             IMAGE_TAG: ${{ steps.image.outputs.tag }}
         - id: head
           run: |
             head="$(git ls-remote origin refs/heads/main | cut -f1)"
             if [ "$head" = "$GITHUB_SHA" ]; then latest=true; else latest=false; fi
             echo "latest=$latest" >> "$GITHUB_OUTPUT"

     deploy:
       needs: build
       if: github.event_name == 'push' && github.ref == 'refs/heads/main' && needs.build.outputs.latest == 'true'
       runs-on: [self-hosted, linux, X64]
       permissions:
         contents: read
         packages: read
       concurrency:
         group: deploy-production
         cancel-in-progress: true
       env:
         DEPLOY_PATH: ${{ vars.DEPLOY_PATH }}
       steps:
         - uses: actions/checkout@v7
         - run: |
             : "${DEPLOY_PATH:?저장소 변수 DEPLOY_PATH가 필요합니다}"
             mkdir -p "$DEPLOY_PATH/scripts/deploy" "$DEPLOY_PATH/infra/postgres"
             cp docker-compose.prod.yml "$DEPLOY_PATH/"
             cp scripts/deploy/*.sh "$DEPLOY_PATH/scripts/deploy/"
             cp -r infra/postgres/init "$DEPLOY_PATH/infra/postgres/"
         - run: echo "$TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
           env:
             TOKEN: ${{ github.token }}
         - run: sh "$DEPLOY_PATH/scripts/deploy/deploy.sh" "$TAG"
           env:
             TAG: ${{ needs.build.outputs.tag }}
         - if: always()
           run: docker logout ghcr.io
   ```

6. **`AGENTS.md` 갱신**:
   - GitHub(`seophohoho/inryeokssamuso`, Public)가 메인 저장소이고, GitHub Actions가 SSAFY GitLab으로 자동 미러링한다는 규칙으로 업데이트.
   - `main`에는 직접 push 금지, 오직 GitHub에서 `dev → main` PR 머지로만 운영 배포한다는 규칙 명시.

### 6-2. GitHub 보안 설정 (Public 필수!) · 저장소 변수(`DEPLOY_PATH`) · `main` 브랜치 보호 (클릭 순서)

> **경고 — Public 저장소 + Self-Hosted Runner 필수 보안 순서!**  
> `seophohoho/inryeokssamuso`는 **Public** 저장소이므로, **반드시 Phase 6-3(서버 러너 설치)보다 먼저** 아래 1번 설정을 켜야 합니다. 외부인이 포크 후 `.github/workflows/`를 변조해 PR을 보내더라도 관리자 승인 없이는 절대 실행되지 않도록 막아 줍니다. 앞으로도 외부인 PR은 워크플로 파일 변경 내용을 직접 확인하기 전까지 절대 `Approve and run`을 누르지 마세요!

1. **[최우선 필수] 외부 기여자 워크플로 승인 강제**:
   - [https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso) → **`Settings`** → 왼쪽 **`Actions`** → **`General`** 클릭.
   - **Fork pull request workflows from outside collaborators** 항목에서 **`Require approval for all external contributors`** 선택 → **`Save`** 클릭!
   - 아래 **Workflow permissions**가 **`Read repository contents and packages permissions`**(최소 권한)로 되어 있는지 함께 확인합니다.
2. **저장소 변수 `DEPLOY_PATH` 등록**:
   - 왼쪽 **`Secrets and variables`** → **`Actions`** 클릭.
   - 상단의 **`Variables`** 탭 클릭 _(Secrets 탭이 아니라 Variables 탭입니다!)_.
   - **`New repository variable`** 클릭:
     - **Name**: `DEPLOY_PATH`
     - **Value**: `/srv/insa`
     - **`Add variable`** 클릭.
3. **(강력 권장) `main` 브랜치 보호 규칙 걸기**:
   - 왼쪽 **`Rules`** → **`Rulesets`** → **`New ruleset`** → **`New branch ruleset`** 클릭.
   - **Ruleset Name**: `protect-main`
   - **Enforcement status**: `Active`
   - **Target branches** → **`Add target`** → **`Include by pattern`** → `main` 입력 후 추가.
   - 아래 항목 체크:
     - **`Restrict deletions`** (브랜치 삭제 금지)
     - **`Block force pushes`** (강제 푸시 금지)
     - **`Require a pull request before merging`** (직접 push 금지, 반드시 PR로만 머지)
   - 맨 아래 **`Create`** 클릭.

### 6-3. Oracle 서버에 GitHub Self-Hosted Runner 설치하기 (클릭 순서)

이 러너를 서버에 띄워 두면, GitHub가 SSH로 접속하지 않고 **Oracle 서버가 직접 GitHub에서 배포 명령을 받아와 실행**합니다.

1. GitHub 저장소 → **`Settings`** → 왼쪽 **`Actions`** → **`Runners`** 클릭.
2. 오른쪽 위 초록색 **`New self-hosted runner`** 버튼 클릭.
3. 설정 선택:
   - **Runner image**: **`Linux`**
   - **Architecture**: **`x64`** _(주의! AMD E5.Flex 서버는 x86_64이므로 반드시 `x64` 선택!)_
4. 화면에 나오는 **Download**와 **Configure** 명령어를 복사해 Oracle 서버 SSH 터미널에서 **`deployer` 계정으로 전환한 뒤** 실행합니다.

```sh
sudo su - deployer
mkdir -p ~/actions-runner && cd ~/actions-runner
```

- GitHub 화면의 **Download** 섹션 명령어(`curl -o actions-runner-linux-x64-...` 와 `tar xzf ...`)를 그대로 붙여넣고 실행합니다.
- GitHub 화면의 **Configure** 섹션 명령어(`./config.sh --url https://github.com/... --token ...`)를 그대로 붙여넣고 실행합니다.
  - 질문이 나오면 아래처럼 답합니다(대부분 엔터로 기본값 선택):
    - `Enter the name of the runner group...` → **Enter**
    - `Enter the name of runner:` → `insa-oracle-prod` 입력 후 **Enter**
    - `Enter any additional labels...` → **Enter** _(기본으로 `self-hosted, Linux, X64` 라벨이 자동 부여됩니다!)_
    - `Enter name of work folder:` → **Enter**
- `./run.sh`는 실행하지 말고 `exit`로 `ubuntu` 계정으로 돌아온 뒤, **백그라운드 시스템 서비스로 등록**해 서버 재부팅 시에도 자동 시작되게 합니다!

```sh
exit
cd /home/deployer/actions-runner
sudo ./svc.sh install deployer
sudo ./svc.sh start
sudo ./svc.sh status
```

5. `active (running)`이 뜨면 GitHub 저장소 **`Settings → Actions → Runners`** 페이지를 새로고침합니다.
6. `insa-oracle-prod` 옆에 초록색 **`Idle`** 배지가 보이면 설치 대성공입니다!

> **참고: Self-Hosted Runner 대신 SSH 배포를 쓰고 싶다면?**  
> 서버에 러너를 깔기 싫다면 Oracle VCN 방화벽 22번을 `0.0.0.0/0`으로 열고 GitHub Secrets에 `SSH_PRIVATE_KEY`, `SERVER_HOST`, `SERVER_USER`를 등록해 `deploy.yml`에서 `ssh`로 `deploy.sh`를 호출하는 방식도 가능합니다. 하지만 **22번 포트를 전 세계에 열지 않고 SSH 키도 GitHub에 저장하지 않는 Self-Hosted Runner 방식**이 보안상 훨씬 우수합니다.

---

## Phase 7. 첫 자동 배포 · SSL 인증서 발급 · 초기 데이터 설정

드디어 서비스에 생명을 불어넣는 순간입니다!

### 7-1. `dev → main` 첫 PR 생성 및 자동 배포 실행 (클릭 순서)

1. Phase 6-1의 코드 변경사항이 GitHub `dev` 브랜치에 머지되었고, `Actions` 탭에서 `ci`와 `mirror-to-gitlab`이 모두 초록색(✅)인지 확인합니다.
2. GitHub 저장소([https://github.com/seophohoho/inryeokssamuso](https://github.com/seophohoho/inryeokssamuso)) 상단 **`Pull requests`** 탭 클릭 → **`New pull request`** 클릭.
3. 브랜치 선택:
   - **base**: `main` ← **compare**: `dev`
4. **`Create pull request`** 클릭 → 제목에 `release: 1차 운영 배포` 입력 → **`Create pull request`** 클릭.
5. `ci` 검사가 통과하면 **`Merge pull request`** → **`Confirm merge`** 클릭!
   - **주의**: 머지 직후 나타나는 `Delete branch` 버튼은 **절대 누르지 마세요!** (`dev` 브랜치가 지워집니다!)
6. 상단 **`Actions`** 탭으로 이동해 `deploy` 워크플로가 순서대로 초록불이 켜지는지 지켜봅니다.
   - `checks` (약 2~4분): 전체 테스트 통과
   - `build` (약 4~7분): x86_64 이미지 5개 빌드 후 GHCR 업로드
   - `deploy` (약 2~4분): Oracle 서버 러너가 이미지 pull 후 `docker compose up -d`, 마이그레이션, Airflow DAG 활성화까지 자동 실행!
7. Oracle 서버 SSH 터미널에서 모든 컨테이너가 `Up (healthy)`인지 확인합니다.
   ```sh
   cd /srv/insa
   sudo -u deployer docker compose -f docker-compose.prod.yml ps
   ```
   > 처음 부팅 시 Airflow 4개 컨테이너와 Elasticsearch가 `healthy`가 되기까지 2~3분 걸릴 수 있습니다.

### 7-2. 첫 HTTPS 인증서 발급 (Let's Encrypt)

처음 배포 직후에는 진짜 인증서가 없어서 Nginx가 임시 자체 서명(dummy) 인증서로 떠 있습니다. 이제 `certbot`으로 진짜 인증서를 받습니다.

> **주의**: Let's Encrypt는 같은 도메인에 **주당 5회 발급 제한**이 있습니다. 반드시 연습(staging)으로 먼저 성공을 확인한 뒤 정식 발급하세요!

#### (1) 연습용(Staging)으로 발급 테스트

```sh
cd /srv/insa
sudo -u deployer sh -c 'CERTBOT_STAGING=1 sh scripts/deploy/init-cert.sh'
```

- `Successfully received certificate.` 문구가 나오면 도메인·방화벽·웹루트 경로가 모두 완벽하다는 뜻입니다!

#### (2) 연습용 인증서 파일 깔끔하게 지우기

연습용 인증서가 `live` 폴더에 남아 있으면 정식 발급 시 경로가 `-0001`로 꼬입니다. 반드시 지우고 정식 발급합니다.

```sh
cd /srv/insa
DOMAIN=$(sudo -u deployer grep '^DOMAIN=' .env | cut -d= -f2-)
sudo -u deployer docker compose -f docker-compose.prod.yml run --rm --no-deps --entrypoint sh certbot -c \
  "rm -rf /etc/letsencrypt/live/$DOMAIN /etc/letsencrypt/archive/$DOMAIN /etc/letsencrypt/renewal/$DOMAIN.conf"
```

#### (3) 정식(Production) 인증서 발급

```sh
cd /srv/insa
sudo -u deployer sh scripts/deploy/init-cert.sh
```

- `Successfully received certificate.`가 뜨고 스크립트가 자동으로 `select-ssl.sh`와 `nginx -s reload`를 실행합니다!
- 이제 브라우저에서 **`https://<내_도메인>`**을 열어 주소창에 자물쇠(안전한 연결)가 뜨는지 확인하세요!
- 이후 인증서 갱신은 `certbot` 컨테이너가 12시간마다 자동 시도하고, `web` 컨테이너가 6시간마다 인증서를 자동 리로드하므로 손댈 필요가 없습니다.

### 7-3. Elasticsearch 검색 인덱스 생성 (최초 1회)

인덱스 정의 파일(`infra/elasticsearch/indices/*.json`)을 이용해 검색 인덱스를 생성합니다.

**방법 A — 내 맥북에서 SSH 터널 열어 실행 (가장 간편)**

1. 맥북 터미널 #1에서 SSH 터널 열기:
   ```sh
   ssh -i ~/.ssh/inryeokssamuso-oci.key -N -L 9200:127.0.0.1:9200 -L 8090:127.0.0.1:8090 -L 15432:127.0.0.1:15432 -L 3000:127.0.0.1:3000 ubuntu@<서버_고정_IP>
   ```
2. 맥북 터미널 #2에서 인덱스 생성 스크립트 실행:

   ```sh
   cd /Users/ihoseob/Desktop/seophohoho/workspace/ssafy_/inryeokssamuso
   ELASTICSEARCH_URL=http://localhost:9200 sh infra/elasticsearch/create-indices.sh
   ```

   - `created ...` (이미 있으면 `skip ...`) 메시지가 출력되면 완료!

3. 터널이 열려 있는 동안 브라우저에서 관리 화면도 볼 수 있습니다.
   - **Grafana (모니터링)**: `http://localhost:3000` (로그인 없음)
   - **Airflow**: `http://localhost:8090`

### 7-4. Django 관리자 계정 만들기 & DB 백업 1회 테스트

Oracle 서버 SSH 터미널에서 실행합니다.

```sh
cd /srv/insa

# 1. Django 관리자(/admin/) 계정 생성
sudo -u deployer docker compose -f docker-compose.prod.yml exec api python manage.py createsuperuser

# 2. DB 백업 DAG 1회 수동 실행
sudo -u deployer docker compose -f docker-compose.prod.yml exec -T airflow-scheduler airflow dags trigger database_backup
```

- 1~2분 뒤 Oracle Cloud 콘솔 → **`Storage` → `Buckets` → `inryeokssamuso-db-backups`**로 들어가 `app-db/20261221T...dump` 파일이 올라와 있으면 백업까지 완벽합니다! (이후 매일 0시, 6시, 12시, 18시마다 자동 실행, 실패 시 5분 간격 최대 2회 재시도)

---

## Phase 8. 최종 동작 검증 · Cloudflare 프록시 전환(선택) · 일상 운영

### 8-1. 최종 배포 완료 체크리스트

아래 항목을 하나씩 확인해 모두 통과하면 배포 완료입니다!

- [ ] **HTTP → HTTPS 자동 리다이렉트**: `curl -I http://<내_도메인>` → `301 Moved Permanently`, `Location: https://<내_도메인>/`
- [ ] **프론트엔드 화면 & SPA 새로고침**: `https://<내_도메인>` 접속 및 하위 경로에서 새로고침(F5) 시 404 없이 정상 표시
- [ ] **API & Realtime 헬스체크**:
  - `curl https://<내_도메인>/api/v1/health` → 200 OK
  - `curl https://<내_도메인>/realtime/health` → 200 OK
- [ ] **내부 API 외부 차단 확인**: `curl -I https://<내_도메인>/internal/v1/health` → 반드시 `404`
- [ ] **관리자 화면 CSS 확인**: `https://<내_도메인>/admin/` 접속 시 스타일이 깨지지 않고 로그인 가능
- [ ] **민감 포트 외부 차단 확인** (내 맥북 터미널에서 실행, 모두 타임아웃/거부되어야 정상!):
  - `nc -vz -w 3 <서버_고정_IP> 9200` (차단)
  - `nc -vz -w 3 <서버_고정_IP> 8090` (차단)
  - `nc -vz -w 3 <서버_고정_IP> 15432` (차단)
  - `nc -vz -w 3 <서버_고정_IP> 3000` (차단)
- [ ] **모니터링**: SSH 터널을 열고 `http://localhost:3000`에서 Grafana 화면 확인
- [ ] **텔레그램 알림**: [ALERT_SETUP.md](ALERT_SETUP.md) 4번대로 시험 메시지 수신 확인
- [ ] **Mattermost 회원가입 인증**: 회원가입 화면에서 코드 발급 → SSAFY Mattermost에 `/인력싸무소 <코드>` 입력 → 웹 화면 자동 인증 완료 확인
- [ ] **GitHub OAuth 연동**: 프로필 설정에서 GitHub 계정 연동 팝업 → `/github/connected` 정상 복귀 확인
- [ ] **메타버스 실시간 WebSocket**: 메타버스 입장, 캐릭터 이동, 실시간 채팅, 다른 브라우저(시크릿 창)에서 실시간 동기화 확인
- [ ] **AI 추천 / 자연어 탐색**: AI 팀원 추천 또는 탐색 Agent 1회 호출 성공 확인
- [ ] **GitHub → SSAFY GitLab 자동 미러링**: `https://lab.ssafy.com/seop0937/final-pjt`에 `dev`와 `main` 모두 최신 커밋으로 동일하게 반영 확인
- [ ] **서버 자원 여유 확인**: 서버에서 `free -h`와 `docker stats --no-stream` 실행해 메모리 사용량 점검

### 8-2. Cloudflare 프록시(주황 구름 🟠) 켤지 말지 결정 및 전환 방법

Phase 8-1까지 **회색 구름(`DNS only`)**으로 모든 기능이 완벽히 동작하는 것을 확인한 뒤, 두 가지 운영 모드 중 선택합니다.

> **현재: 모드 B 사용 중** (2026-12-24, D667)

| 항목      | 모드 A: 회색 구름 유지 (`DNS only`)                                                                       | 모드 B: 주황 구름 켜기 (`Proxied`)                                                        |
| --------- | --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 장점      | 설정 변경 없음, Colyseus WebSocket 직접 연결(초저지연·타임아웃 간섭 없음), Certbot HTTP-01 갱신 100% 보장 | Oracle 서버 IP 숨김, Cloudflare 무료 DDoS 방어·WAF·정적 자산 CDN 캐시 활용                |
| 단점      | DNS 조회 시 Oracle 서버 IP 노출, Cloudflare WAF/DDoS 미적용                                               | 설정을 잘못하면 무한 리다이렉트·인증서 갱신 실패 가능, 유휴 WebSocket 간섭 여부 확인 필요 |
| 추천 상황 | **SSAFY 시연·발표 기간 안정성 최우선**                                                                    | **외부 공개 운영·보안 강화 원할 때**                                                      |

#### 모드 B(주황 구름 🟠)로 전환하고 싶다면 — **반드시 아래 4가지를 먼저 설정한 뒤 구름을 켜세요!**

1. Cloudflare 대시보드 → 왼쪽 **`SSL/TLS`** → **`Overview`** → Encryption mode를 **`Configure`** 클릭 후 반드시 **`Full (strict)`** 선택!
   - **절대 `Flexible`로 두지 마세요!** (`Flexible`은 Cloudflare가 Nginx 80포트로 요청을 보내는데, Nginx 80포트가 다시 `https://`로 301 리다이렉트를 돌려보내 **무한 리다이렉트 루프**가 발생합니다.)
2. Cloudflare 왼쪽 **`SSL/TLS`** → **`Edge Certificates`** → **`Always Use HTTPS`** 토글을 **`OFF`**로 둡니다.
   - 이유: Nginx가 이미 일반 경로는 301로 HTTPS 리다이렉트하면서, Let's Encrypt 갱신 경로(`/.well-known/acme-challenge/`)만 HTTP로 열어 두도록 설정되어 있습니다. Cloudflare가 `Always Use HTTPS`를 켜면 90일 뒤 자동 갱신이 막힐 수 있습니다.
3. Cloudflare 왼쪽 **`Network`** → **`WebSockets`** 토글이 **`ON`**인지 확인합니다. (기본값 ON — 메타버스 Colyseus 필수)
4. Cloudflare 왼쪽 **`Caching`** → **`Configuration`** → **`Browser Cache TTL`**을 **`Respect Existing Headers`**로 바꿉니다.
5. 이제 왼쪽 **`DNS` → `Records`**에서 `A` 레코드의 **`Edit`** → **Proxy status**를 **`Proxied (주황 구름 🟠)`**으로 켜고 **`Save`**!
6. 전환 직후 브라우저에서 `https://<내_도메인>` 접속 및 **메타버스 2~3분 유지·채팅 테스트**를 확인합니다. 만약 메타버스 연결이 자주 끊긴다면 즉시 회색 구름으로 되돌리면 1분 안에 원복됩니다.

> 게임 그림을 바꿔 배포한 뒤에는 **`Caching` → `Configuration` → `Purge Everything`**을 누릅니다. 누르지 않으면 옛 그림이 한동안 남습니다.

---

## 일상 개발·배포 루틴 및 장애 대응(롤백·복원)

### 일상적인 코드 개발 & 배포 흐름

```text
1. 로컬(inryeokssamuso)에서 dev 최신화 → worktree & 작업 브랜치 생성
   git fetch origin --prune && git merge --ff-only origin/dev
   git worktree add ../inryeokssamuso-<작업> -b feat/<작업> dev

2. 작업 후 GitHub로 push
   git push -u origin feat/<작업>
   → 자동으로 GitHub Actions `ci` 실행 (테스트 검사)
   → 자동으로 `mirror-to-gitlab` 실행 (SSAFY GitLab에도 복제!)

3. GitHub에서 `feat/<작업> → dev` Pull Request 생성 & 머지 (PR 화면에서 base를 `dev`로 선택!)
   → 자동으로 SSAFY GitLab의 `dev`도 동일하게 갱신!

4. 운영 서버에 반영하고 싶을 때: GitHub에서 `dev → main` Pull Request 생성 & 머지
   → 본문은 `.github/PULL_REQUEST_TEMPLATE/release.md` 틀로 작성 (`gh pr create --base main --head dev --template release.md`)
   → `# 패치노트` 아래부터 본문 끝까지 적은 글이 배포 뒤 GitHub 릴리스에 그대로 올라감. 비었거나 형식이 다르면 `release-notes` 검사 실패
   → 배포가 실패하거나 겹쳐서 릴리스되지 않은 앞 배포 PR의 글은 다음 릴리스에 자동으로 합쳐짐. 새 PR에 옮겨 적지 않음
   → `ci` 검사 → x86_64 이미지 5개 빌드 → GHCR 업로드 → Oracle 서버 자동 무중단 교체!
   → 동시에 SSAFY GitLab의 `main`도 자동 갱신!
```

> **절대 지켜야 할 규칙 2가지**
>
> 1. **SSAFY GitLab(`lab.ssafy.com`) 웹 화면이나 GitLab 원격으로 직접 커밋·MR 머지를 하지 마세요.** 모든 작업은 GitHub에서만 해야 미러링이 꼬이지 않습니다.
> 2. **`main` 브랜치에 직접 push하지 마세요.** 항상 GitHub에서 `dev → main` PR 머지로 배포합니다.

### 문제 발생 시 1분 롤백 방법

방금 나간 배포에 버그가 있다면, 이전 정상 커밋의 앞 7자리 태그로 즉시 되돌릴 수 있습니다.

1. GitHub `main` 커밋 목록에서 직전 정상 커밋의 앞 7자리 해시(예: `97d9196`)를 확인합니다.
2. Oracle 서버 SSH 접속 후 실행합니다.
   ```sh
   cd /srv/insa
   # GHCR 패키지가 기본 Private 상태라면 최초 1회 로그인 필요 (read:packages 권한 GitHub PAT 사용)
   # (패키지 설정에서 Visibility를 Public으로 바꿔 두면 아래 로그인 없이 바로 pull 가능)
   # echo "<GitHub_PAT>" | sudo -u deployer docker login ghcr.io -u seophohoho --password-stdin
   sudo -u deployer sh scripts/deploy/deploy.sh <이전_7자리_태그>
   ```
   > 주의: DB 마이그레이션은 자동으로 되돌려지지 않으므로, 스키마가 바뀐 배포를 롤백할 때는 이전 코드가 새 테이블 구조와 호환되는지 먼저 확인하세요.

### DB 백업 파일에서 복원하는 방법

OCI Object Storage `inryeokssamuso-db-backups` 버킷에서 원하는 시점의 `.dump` 파일을 내려받아 `/srv/insa/backup.dump`에 둔 뒤 실행합니다. 새 DB(`app_restore`)에 먼저 복원한 뒤 이름만 교체하므로, 복원 중 실패해도 기존 DB가 날아가지 않습니다.

```sh
cd /srv/insa
APP="api realtime airflow airflow-scheduler airflow-dag-processor airflow-triggerer grafana"
sudo -u deployer docker compose -f docker-compose.prod.yml stop $APP
sudo -u deployer docker compose -f docker-compose.prod.yml exec -T postgres createdb -U app app_restore
sudo -u deployer docker compose -f docker-compose.prod.yml exec -T postgres pg_restore -U app -d app_restore --no-owner --no-privileges --exit-on-error < /srv/insa/backup.dump
sudo -u deployer docker compose -f docker-compose.prod.yml exec -T postgres psql -U app -d postgres -c 'ALTER DATABASE app RENAME TO app_old' -c 'ALTER DATABASE app_restore RENAME TO app'
sudo -u deployer docker compose -f docker-compose.prod.yml up -d
```

정상 복원 확인 후 기존 DB 삭제:

```sh
sudo -u deployer docker compose -f docker-compose.prod.yml exec -T postgres dropdb -U app app_old
```

### 자주 만나는 문제 빠른 해결 표

| 증상                                                                      | 가장 흔한 원인                                                                          | 해결 방법                                                                                                                                                               |
| ------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `https://<도메인>` 접속 시 **무한 리다이렉트** (`ERR_TOO_MANY_REDIRECTS`) | Cloudflare 주황 구름 + SSL/TLS가 `Flexible`로 설정됨                                    | Cloudflare `SSL/TLS → Overview`에서 **`Full (strict)`**로 변경                                                                                                          |
| `https://<도메인>` **연결 시간 초과** (Timeout)                           | Oracle VCN Security List 또는 Ubuntu `iptables` 둘 중 하나에서 80/443 막힘              | Phase 2-4(VCN)와 Phase 4-1(`iptables -L INPUT`) 둘 다 80, 443 허용 확인                                                                                                 |
| `init-cert.sh` 인증서 발급 실패                                           | Cloudflare 주황 구름 + `Always Use HTTPS` ON, 또는 DNS 전파 전                          | Cloudflare DNS를 **회색 구름(`DNS only`)**으로 두고 `dig +short <도메인>` 확인 후 재시도                                                                                |
| `mirror-to-gitlab` 워크플로 실패 (`pre-receive hook declined`)            | SSAFY GitLab에 `master`/`main`/`dev` 브랜치 보호가 걸려 있거나 기본 브랜치가 `master`임 | `lab.ssafy.com/seop0937/final-pjt` → `Settings → Repository`에서 기본 브랜치를 `dev`로 맞추고 `Protected branches`에서 `Unprotect` (또는 `Allowed to force push` 켜기)  |
| 로그인·회원가입 시 `403 CSRF_FAILED`                                      | `.env`의 `DOMAIN` 값과 실제 접속 도메인이 다름 (`www.` 포함 여부 등)                    | `.env`의 `DOMAIN`을 실제 접속 도메인과 정확히 일치시키고 `api` 재시작                                                                                                   |
| AI 추천·자연어 탐색이 응답하지 않음                                       | `.env`의 `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` 누락·만료 또는 사용 한도 소진            | Phase 5-4 `curl`로 확인한 뒤 키를 바꾸고 `docker compose -f docker-compose.prod.yml up -d`                                                                                                                   |
| Oracle 무료 서버 생성 시 `Out of host capacity`                           | 오사카 리전 무료 재고 일시 부족                                                         | 새벽 시간대 재시도 또는 Pay-As-You-Go 전환(Always Free 한도 내 0원 + $1 예산 알림 설정)                                                                                 |
| Oracle 서버에서 `elasticsearch` 컨테이너가 자꾸 재시작됨                  | `vm.max_map_count` 미설정 또는 메모리 부족                                              | `sysctl vm.max_map_count`가 `262144`인지 확인, `free -h`로 Swap 4 GB 활성화 확인                                                                                        |
| GitLab 미러가 어느 날 갑자기 인증 실패                                    | 발급한 GitLab Access Token 만료일 도래                                                  | SSAFY GitLab에서 새 토큰 발급 → GitHub `Settings → Secrets → GITLAB_MIRROR_TOKEN` 갱신                                                                                  |
| Oracle Always Free 7일 유휴 회수 걱정                                     | 7일간 CPU·메모리·네트워크 모두 20% 미만 시 회수 정책                                    | 인력싸무소는 12개 컨테이너와 1분 주기 Airflow DAG가 상시 실행되어 메모리 사용률이 20% 이상 유지되지만, 가끔 `free -h`로 확인 (종량제 전환 시 유휴 회수 대상에서 제외됨) |
