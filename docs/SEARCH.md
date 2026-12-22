# 검색 색인 설계 (Elasticsearch)

정의 파일: `infra/elasticsearch/indices/*.json`. 생성: `infra/elasticsearch/create-indices.sh`.

동기화 규칙(1분 배치, `updated_at`, `deleted_at`)은 [API.md](API.md)의 "읽는 저장소와 최신성"과 [ERD.md](ERD.md)의 공통 규칙을 따른다. 여기서 되풀이하지 않는다.

화면의 게시판 조회는 PostgreSQL에서 읽는다. 색인은 에이전트(검색 도구와 추천)만 읽는다(D419). 공모전 목록도 PostgreSQL에서 읽는다(D464). 색인의 공모전은 에이전트 검색 도구와 추천만 읽는다.

## 정한 것

| 항목 | 값 | 근거 |
|---|---|---|
| 문서 단위 | 대상 1건 = 문서 1개 = 벡터 1개 | 사용자 결정 |
| 인덱스 이름 | `students`, `recruitment_posts`, `contests`. 별칭 없음 | 사용자 결정 |
| 문서 ID | PG의 id를 그대로 쓴다 | 다시 색인해도 같은 문서를 덮어쓴다(멱등성) |
| 샤드·복제본 | 1, 0 | 노드 1대(D77). 복제본을 둘 노드가 없다 |
| 형태소 분석 | nori, `decompound_mode: none` | 사용자 결정 |
| 분석기 | `korean` = nori 토크나이저 + lowercase + 품사 필터 | |
| 벡터 | `dense_vector`, cosine, 1536차원 | `text-embedding-3-small` |
| 정의에 없는 필드 | `dynamic: strict`. 거부한다 | 필드 타입은 만든 뒤 못 바꾼다 |

## 인덱스별 필드

### students

| 필드 | 타입 | 쓰임 |
|---|---|---|
| user_id | keyword | 문서 ID와 같은 값 |
| nickname, introduction | text(korean) | keyword 검색 |
| projects.title, projects.description | text(korean) | keyword 검색 |
| projects.id | keyword | 추천 근거(evidence)의 `source_id` |
| projects.role | text(korean) | 표시 |
| projects.url, projects.started_on, projects.ended_on | keyword, date, date | 표시 |
| participation_status | keyword | 필터 |
| campus | keyword | 필터, 목록 응답. 강제하지 않는다 |
| cohort, class_no | integer | 필터, 목록 응답. 강제하지 않는다 |
| desired_roles | keyword | 필터 `desired_role` |
| interest_domains | keyword | 필터 `interest_domain` |
| technology_ids | keyword | 필터 `technology_ids` |
| technologies.id, technologies.name, technologies.aliases | keyword | 목록 응답 |
| github_repositories | 색인 안 함, `_source`에만 | 표시. 추천 근거 문장과 `source_id`를 꺼낼 때 쓴다 |
| created_at, updated_at | date | 정렬 |
| embedding | dense_vector | 추천 |
| embedding_hash | keyword | 동기화만 쓴다. 응답에 내보내지 않는다 |

`GET /students` 목록은 이 색인을 읽지 않고 PostgreSQL을 읽는다(D413). 위 표의 keyword 검색, 필터, 정렬, 목록 응답은 에이전트의 교육생 검색이 쓴다. 추천도 이 색인을 읽는다. `GET /choices`는 이 색인을 읽지 않고 PostgreSQL에서 센다(D424).

### recruitment_posts

| 필드 | 타입 | 쓰임 |
|---|---|---|
| id | keyword | 문서 ID와 같은 값 |
| title, description | text(korean) | keyword 검색 |
| status | keyword | 필터. 기본 `OPEN` |
| kind | keyword | 목록 응답 |
| roles | keyword | 필터 `role` |
| technology_ids | keyword | 필터 |
| contest_id | keyword | 필터 |
| contest_title | text(korean) | 표시. 모집글이 바뀔 때만 새로 읽는다(D153) |
| contest_url | keyword, 색인 안 함 | 목록 응답. 대회의 원문 주소. `contest_title`과 같은 때에 새로 읽는다 |
| external_url | keyword, 색인 안 함 | 목록 응답. 작성자가 직접 적은 대회 주소 |
| technologies, author | 객체 | 목록 응답. 탈퇴한 작성자의 닉네임은 `탈퇴한 사용자`다 |
| created_at, updated_at | date | 정렬 |
| embedding | dense_vector | 추천 |
| embedding_hash | keyword | 동기화만 쓴다. 응답에 내보내지 않는다 |

`GET /recruitment-posts` 목록과 `GET /choices`는 이 색인을 읽지 않고 PostgreSQL을 읽는다(D420, D424). 이 색인은 추천만 읽는다. 추천은 벡터, 필터, 목록 응답 필드를 쓴다. 에이전트에 모집글 검색 도구가 없어 위 표의 keyword 검색과 정렬을 쓰는 코드는 없다(D425).

### contests

| 필드 | 타입 | 쓰임 |
|---|---|---|
| id | keyword | 문서 ID와 같은 값 |
| source_title, summary, source_description | text(korean) | keyword 검색 |
| kind | keyword | 필터 |
| is_dev_related | boolean | 필터 `dev_only` |
| apply_starts_on, apply_ends_on | date | `open_only`, 정렬 `deadline` |
| technology_ids | keyword | 필터 |
| organizer, technologies | keyword, 객체 | 목록 응답 |
| source_url | keyword, 색인 안 함 | 상세 응답 |
| eligibility, field, region | keyword | 필터 `eligibility`, `field`, `region`. 목록 응답에도 낸다 |
| field_raw, prize, activity_period, region_raw | text(korean) | `field_raw`, `prize`는 keyword 검색에도 쓴다 |
| source_published_at | date | 정렬 |
| embedding | dense_vector | 추천 |

수집·가공 쪽에서 컬럼이 바뀌면 이 정의도 같이 바꾼다. 이미 만든 색인에 새 필드를 더할 때는 아래 "필드를 더하기만 할 때" 방법으로 매핑을 먼저 넣는다.

## 추천 동작

`POST /api/v1/recommendations`가 쓰는 규칙이다. 코드는 `src/api/recommendations/`에 있다.

- 요청 글을 `text-embedding-3-small`로 벡터로 바꾸고 해당 인덱스에서 kNN으로 후보를 찾는다. 후보 수는 `size`의 4배(최소 20)다.
- `TEAMMATE`는 두 단계다. 먼저 역할 중 하나를 희망하고 기술을 모두 가진 교육생만 kNN 필터로 걸러 찾는다(`EXACT`). `include_similar`가 `true`이거나 조건이 비어 있으면 모자란 자리를 필터 없이 찾은 비슷한 교육생(`SIMILAR`)으로 채운다.
- 같은 단계 안의 순서는 점수, 점수가 같으면 요청한 기술·역할 단어가 든 근거 문장이 많은 순, 그다음은 `user_id` 순이다. 정확히 일치한 사람끼리는 기술·역할 항목이 모두 1이라 의미 유사도(프로젝트와 소개가 요청과 얼마나 가까운지)가 순서를 가른다.
- 요청 글: `TEAMMATE`는 모집글 제목·본문과 찾는 역할·기술, `TEAM`과 `CONTEST`는 내 소개·프로젝트·희망 역할·보유 기술이다.
- 대상 범위: `TEAMMATE`는 `SEEKING`인 다른 교육생, `TEAM`은 내 글이 아닌 `OPEN` 모집글, `CONTEST`는 개발 관련이고 접수가 끝나지 않은(마감일 없는 것 포함) 공고다.
- 점수는 벡터 유사도 0.6, 기술 겹침 0.25, 역할 겹침 0.15를 가중평균하고 소수 둘째 자리까지 쓴다. 요청에 기술이나 역할이 없으면 그 항목은 빼고 나머지로 다시 나눈다. `CONTEST`는 역할을 쓰지 않는다.
- 근거(`evidence`)는 대상 문서에서 요청 글의 단어가 가장 많이 든 문장을 최대 3개 고른다. 겹치는 것이 없으면 1개만 낸다. 교육생의 `PROFILE`은 `source_id`로 `user_id`를 쓴다.
- 이유(`reason`)는 LLM이 한 번에 한 문장씩 쓴다. LLM 호출이 실패하거나 형식이 틀리면 겹치는 기술과 역할로 만든 기본 문장을 쓴다. 임베딩 호출이 실패하면 `503 AI_UNAVAILABLE`이다.
- 결과는 `recommendation_requests`와 `recommendation_items`에 저장한다. 다시 조회할 때는 색인에서 대상을 읽어 오므로 지워진 대상은 목록에서 빠진다. 임베딩이 실패한 요청도 `FAILED`로 남긴다.
- API 컨테이너에도 `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`이 필요하다. `docker-compose.yml`의 `x-api`에 넣었다.

## 직접 확인한 것 (ES 9.6.0, nori 플러그인 9.6.0)

- 세 인덱스를 `create-indices.sh`로 만들었다. 두 번째 실행은 모두 건너뛴다.
- API.md의 검색 조건이 모두 동작했다.
  - keyword(여러 필드), 필터(여러 개 동시), 정렬(`latest`, `deadline`), `open_only`
  - kNN과 필터를 함께 쓰는 검색
- 정의에 없는 필드를 넣으면 거부된다.
- 확인에 쓴 인덱스와 문서는 모두 지웠다.

## 알아 둘 것

- **차원은 만들 때 정해진다.** 세 인덱스 모두 `dims` 1536(`text-embedding-3-small`)으로 만든다. 다른 길이는 거부되므로 임베딩 모델을 바꾸면 인덱스를 다시 만들어야 한다.
- **외래어는 쪼개진다.** `none`이어도 사전에 없는 단어는 나뉜다. '해커톤' → '해커'+'톤', '백엔드' → '백'+'엔드'. 검색어도 같은 방식으로 나뉘어서 '해커톤'으로는 잘 찾는다. 다만 '해커'로 검색해도 '해커톤' 문서가 걸린다.
- **정렬 기준은 가정이다.** `latest`는 students `updated_at`, recruitment_posts `created_at`, contests `source_published_at`으로 둔다. API.md에 기준이 적혀 있지 않다.
- **`open_only`는 `apply_ends_on`이 없는 공모전을 뺀다.** 마감일을 못 뽑은 공모전은 `open_only=true`에서 안 보인다.
- **`github_repositories`는 검색되지 않는다.** API.md의 students 검색은 닉네임, 소개, 프로젝트만 본다. 저장소 설명까지 검색하려면 매핑을 바꿔야 한다.

## 매핑을 바꿀 때

필드 타입은 만든 뒤 바꿀 수 없고, 벡터는 PostgreSQL에 없다. 그래서 지우기 전에 반드시 복사한다. 직접 해 보고 벡터가 보존되는 것을 확인했다.

1. 같은 정의로 `<이름>_backup`을 만든다: `curl -X PUT $ES/<이름>_backup -H 'Content-Type: application/json' --data-binary @infra/elasticsearch/indices/<이름>.json`
2. 복사한다: `POST _reindex` (`source` = 원본, `dest` = `_backup`)
3. 원본을 지우고, 바뀐 정의로 `create-indices.sh`를 실행한다.
4. 되돌린다: `POST _reindex` (`source` = `_backup`, `dest` = 원본). 바뀐 필드는 이때 값을 채운다.
5. 검색이 맞는지 보고 `_backup`을 지운다.

3~4 사이에는 그 인덱스가 없다. 검색 API는 `503 SEARCH_UNAVAILABLE`이다. 별칭을 쓰지 않기로 해서 생기는 비용이다.

필드를 더하기만 할 때는 지우지 않는다. 이미 있는 인덱스에 새 필드만 더한다: `curl -X PUT $ES/<이름>/_mapping -H 'Content-Type: application/json' -d '{"properties": {"<필드>": {…}}}'`. 더하지 않으면 `dynamic: strict`라서 그 필드가 든 문서의 색인이 실패한다.

### 기술 별칭(`technologies.aliases`)

2026-12-22 이전에 만든 색인 세 개에는 이 필드가 없다. 새 파이프라인을 배포하기 전에 아래를 먼저 실행한다. 옛 파이프라인은 이 필드가 있어도 그대로 돈다.

```sh
for name in students recruitment_posts contests; do
  curl -X PUT "$ELASTICSEARCH_URL/$name/_mapping" -H 'Content-Type: application/json' \
    -d '{"properties": {"technologies": {"properties": {"aliases": {"type": "keyword"}}}}}'
done
```

- 별칭은 문서를 색인할 때 함께 복사한다(D519). 별칭만 바뀌면 문서의 버전(`updated_at`)이 그대로라 다시 색인하지 않는다.
- 별칭 없이 색인된 문서는 API가 빈 배열로 채워 낸다. 대상이 수정되어 다시 색인되면 별칭이 들어간다.

## contests 임베딩

- 모델은 `text-embedding-3-small`(1536차원)이고, SSAFY GMS를 `LLM_API_KEY`, `LLM_BASE_URL`로 호출한다. 따로 정하는 환경 변수는 없다.
- 넣는 글은 제목, 주최, 종류, 기술, 요약, 설명을 `라벨: 값` 줄로 이은 것이다. 비어 있는 항목은 빼고 6000자까지 쓴다.
- `contest_index_sync` DAG가 색인하면서 만든다. 새로 색인하거나 바뀐 공고, 그리고 임베딩이 없는 공고만 만든다. 변화가 없으면 호출하지 않는다.
- 개발 관련(`is_dev_related`가 참)으로 판정된 공고만 만든다. 개발 무관이거나 아직 판정 전인 공고는 벡터 없이 색인한다. 판정이 나중에 바뀌면 `updated_at`이 바뀌어 다음 실행에서 다시 색인되며 이때 벡터를 만들거나 지운다. 없는 벡터를 채우는 조회도 개발 관련 공고만 대상으로 한다.
- 호출이 실패하면 그 공고는 임베딩 없이 색인하고 다음 실행에서 다시 만든다. 색인은 막지 않는다.
- `LLM_API_KEY`가 없으면 임베딩을 만들지 않고 기존 벡터도 건드리지 않는다.
- 벡터는 PostgreSQL에 없다. 색인을 지우면 다음 동기화에서 전부 다시 만든다(공고 90건 안팎이면 몇 초).

## students, recruitment_posts 동기화

- DAG는 `student_index_sync`, `recruitment_post_index_sync`다. 순서는 `src/pipeline/indexers/sync.py`에 있고 두 인덱스가 함께 쓴다.
- 부모와 자식을 SQL 한 문장으로 읽는다. 자식 행을 바꾸는 쪽은 같은 트랜잭션에서 부모의 `updated_at`을 올려야 한다. 따로 올리면 옛 자식이 색인에 남을 수 있다.
- 교육생의 버전은 `profiles.updated_at`이다. 탈퇴한 교육생은 색인에서 지운다. 연동을 해제한 GitHub 계정의 저장소는 뺀다.
- 임베딩에 넣을 글은 students가 소개와 프로젝트 제목·설명, recruitment_posts가 제목과 설명이다.
- 글을 만드는 함수는 `students.py`와 `recruitment_posts.py`의 `build_text`에 연결한다. 비어 있으면(`None`) 벡터 없이 문서만 색인한다. 글이 없으면 빈 문자열을 돌려줘야 한다.
- 글 규칙을 바꾸면 같은 자리의 `text_version`을 올린다. 올리지 않으면 이미 있는 문서는 옛 규칙의 벡터로 남는다.

| 상황 | 벡터와 `embedding_hash` |
|---|---|
| 글이 그대로 | 건드리지 않는다. 호출도 없다 |
| 글이 바뀌고 호출 성공 | 둘 다 새로 쓴다 |
| 글이 바뀌고 호출 실패, 또는 `LLM_API_KEY` 없음 | 둘 다 비운다. 다음 실행에서 다시 만든다 |
| 글이 비어 있음 | 벡터는 비우고 해시만 쓴다. 다시 시도하지 않는다 |

소개와 프로젝트가 모두 빈 교육생은 벡터가 없어서 벡터 검색에 나오지 않는다.

2026-12-17 이전에 만든 `students`와 `recruitment_posts`는 새 필드를 거부한다. 그때까지 채우는 코드가 없어 비어 있으므로 지우고 다시 만든다.

```sh
curl -X DELETE "$ELASTICSEARCH_URL/students,recruitment_posts"
infra/elasticsearch/create-indices.sh
```

## 아직 정하지 않은 것

- 사용자 사전. '해커톤'처럼 쪼개지면 안 되는 단어를 등록할지.
