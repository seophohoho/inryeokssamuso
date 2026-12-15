# 검색 색인 설계 (Elasticsearch)

정의 파일: `infra/elasticsearch/indices/*.json`. 생성: `infra/elasticsearch/create-indices.sh`.

동기화 규칙(1분 배치, `updated_at`, `deleted_at`)은 [API.md](API.md)의 "읽는 저장소와 최신성"과 [ERD.md](ERD.md)의 공통 규칙을 따른다. 여기서 되풀이하지 않는다.

## 정한 것

| 항목 | 값 | 근거 |
|---|---|---|
| 문서 단위 | 대상 1건 = 문서 1개 = 벡터 1개 | 사용자 결정 |
| 인덱스 이름 | `students`, `recruitment_posts`, `contests`. 별칭 없음 | 사용자 결정 |
| 문서 ID | PG의 id를 그대로 쓴다 | 다시 색인해도 같은 문서를 덮어쓴다(멱등성) |
| 샤드·복제본 | 1, 0 | 노드 1대(D77). 복제본을 둘 노드가 없다 |
| 형태소 분석 | nori, `decompound_mode: none` | 사용자 결정 |
| 분석기 | `korean` = nori 토크나이저 + lowercase + 품사 필터 | |
| 벡터 | `dense_vector`, cosine, 차원은 비워 둠 | 아래 "미정" |
| 정의에 없는 필드 | `dynamic: strict`. 거부한다 | 필드 타입은 만든 뒤 못 바꾼다 |

## 인덱스별 필드

### students

| 필드 | 타입 | 쓰임 |
|---|---|---|
| user_id | keyword | 문서 ID와 같은 값 |
| nickname, introduction | text(korean) | keyword 검색 |
| projects.title, projects.description | text(korean) | keyword 검색 |
| projects.id, projects.role | keyword | 추천 근거(evidence)의 `source_id` |
| participation_status | keyword | 필터 |
| desired_roles | keyword | 필터 `desired_role` |
| interest_domains | keyword | 필터 `interest_domain` |
| technology_ids | keyword | 필터 `technology_ids` |
| technologies.id, technologies.name | keyword | 목록 응답 |
| github_repositories | 색인 안 함, `_source`에만 | 추천 근거 문장을 꺼낼 때만 쓴다 |
| created_at, updated_at | date | 정렬 |
| embedding | dense_vector | 추천 |

### recruitment_posts

| 필드 | 타입 | 쓰임 |
|---|---|---|
| id | keyword | 문서 ID와 같은 값 |
| title, description | text(korean) | keyword 검색 |
| status | keyword | 필터. 기본 `OPEN` |
| roles | keyword | 필터 `role` |
| technology_ids | keyword | 필터 |
| contest_id | keyword | 필터 |
| headcount, accepted_count | short | 목록 응답 |
| technologies, author | 객체 | 목록 응답 |
| created_at, updated_at | date | 정렬 |
| embedding | dense_vector | 추천 |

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
| source_published_at | date | 정렬 |
| embedding | dense_vector | 추천 |

contests는 담당이 달라서 필드만 API.md에 맞췄다. 수집·가공 쪽에서 컬럼이 바뀌면 이 정의도 같이 바꾼다.

## 직접 확인한 것 (ES 9.6.0, nori 플러그인 9.6.0)

- 세 인덱스를 `create-indices.sh`로 만들었다. 두 번째 실행은 모두 건너뛴다.
- API.md의 검색 조건이 모두 동작했다.
  - keyword(여러 필드), 필터(여러 개 동시), 정렬(`latest`, `deadline`), `open_only`
  - kNN과 필터를 함께 쓰는 검색
- 정의에 없는 필드를 넣으면 거부된다.
- 확인에 쓴 인덱스와 문서는 모두 지웠다.

## 알아 둘 것

- **차원은 만들 때 정해진다.** `contests`는 `dims` 1536(`text-embedding-3-small`)으로 만든다. 다른 길이는 거부되므로 임베딩 모델을 바꾸면 인덱스를 다시 만들어야 한다. `recruitment_posts`와 `students`는 아직 `dims`를 비워 두었고, 처음 들어온 벡터의 길이로 고정된다.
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

## contests 임베딩

- 모델은 `text-embedding-3-small`(1536차원)이고, SSAFY GMS를 `LLM_API_KEY`, `LLM_BASE_URL`로 호출한다. 따로 정하는 환경 변수는 없다.
- 넣는 글은 제목, 주최, 종류, 기술, 요약, 설명을 `라벨: 값` 줄로 이은 것이다. 비어 있는 항목은 빼고 6000자까지 쓴다.
- `contest_index_sync` DAG가 색인하면서 만든다. 새로 색인하거나 바뀐 공고, 그리고 임베딩이 없는 공고만 만든다. 변화가 없으면 호출하지 않는다.
- 호출이 실패하면 그 공고는 임베딩 없이 색인하고 다음 실행에서 다시 만든다. 색인은 막지 않는다.
- `LLM_API_KEY`가 없으면 임베딩을 만들지 않고 기존 벡터도 건드리지 않는다.
- 벡터는 PostgreSQL에 없다. 색인을 지우면 다음 동기화에서 전부 다시 만든다(공고 90건 안팎이면 몇 초).

## 아직 정하지 않은 것

- `recruitment_posts`와 `students`의 임베딩 모델, 차원, 넣을 글. 같은 모델을 쓰면 `contests`와 한 벡터 공간에서 비교할 수 있다.
- 사용자 사전. '해커톤'처럼 쪼개지면 안 되는 단어를 등록할지.
- 동기화 중 일부 문서가 실패했을 때의 처리. [FAILURE.md](FAILURE.md)에서 다룬다.
