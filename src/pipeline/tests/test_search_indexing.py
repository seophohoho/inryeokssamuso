import json
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from indexers import client, embedding, recruitment_posts, students, sync

INDICES_DIR = Path(__file__).resolve().parents[3] / "infra" / "elasticsearch" / "indices"
MOMENT = datetime(2026, 12, 17, 1, 2, 3, 456789, tzinfo=timezone.utc)
EMBEDDING_FIELDS = {"embedding", "embedding_hash"}


class FakeEs:
    def __init__(self, exists=True, indexed=None, failures=()):
        self.exists = exists
        self.indexed = indexed or {}
        self.failures = list(failures)
        self.batches = []

    def index_exists(self, index):
        return self.exists

    def search_states(self, index, id_field):
        return self.indexed

    def bulk(self, actions):
        self.batches.append(actions)
        failures, self.failures = self.failures, []
        return failures

    def documents(self):
        return {
            action[0]["update"]["_id"]: action[1]["doc"]
            for batch in self.batches
            for action in batch
            if "update" in action[0]
        }

    def deleted(self):
        return [action[0]["delete"]["_id"] for batch in self.batches for action in batch if "delete" in action[0]]


class FakeEmbedder:
    MODEL = "model"
    EmbeddingError = embedding.EmbeddingError

    def __init__(self, is_configured=True, fail=False):
        self.is_configured = is_configured
        self.fail = fail
        self.texts = []

    def configured(self):
        return self.is_configured

    def embed(self, texts):
        self.texts.extend(texts)
        if self.fail:
            raise embedding.EmbeddingError("임베딩 호출에 실패했습니다: URLError")
        return [[float(len(text))] for text in texts]


def make_spec(alive, texts=None, text_version=1):
    texts = texts or {}

    def load_documents(conn, ids):
        return [{"id": id_, "text": texts.get(id_, "")} for id_ in ids if id_ in alive]

    return sync.IndexSpec(
        index="things",
        id_field="id",
        load_versions=lambda conn: alive,
        load_documents=load_documents,
        build_text=lambda document: document["text"],
        text_version=text_version,
    )


def state(version, spec=None, text=None):
    text_hash = None if text is None else sync.hash_text(spec, FakeEmbedder, text)
    return {"version": version, "embedding_hash": text_hash}


class SyncTest(unittest.TestCase):
    def test_new_changed_and_removed_documents(self):
        spec = replace(make_spec({"a": 1, "b": 2, "c": 3}), build_text=None)
        es = FakeEs(indexed={"a": state(1), "b": state(1), "gone": state(5)})
        result = sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 2, "deleted": 1, "embedded": 0})
        self.assertEqual(sorted(es.documents()), ["b", "c"])
        self.assertEqual(es.deleted(), ["gone"])

    def test_unchanged_documents_are_skipped(self):
        spec = replace(make_spec({"a": 1}), build_text=None)
        es = FakeEs(indexed={"a": state(1)})
        result = sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 0, "deleted": 0, "embedded": 0})
        self.assertEqual(es.batches, [])

    def test_document_without_version_is_indexed_again(self):
        spec = replace(make_spec({"a": 1}), build_text=None)
        es = FakeEs(indexed={"a": state(None)})
        self.assertEqual(sync.sync(None, spec, es=es, embedder=FakeEmbedder())["indexed"], 1)

    def test_missing_index_stops_before_writing(self):
        es = FakeEs(exists=False)
        with self.assertRaises(client.ElasticsearchError):
            sync.sync(None, make_spec({"a": 1}), es=es, embedder=FakeEmbedder())
        self.assertEqual(es.batches, [])

    def test_failed_documents_do_not_block_the_rest(self):
        spec = replace(make_spec({"a": 1, "b": 1, "c": 1}), build_text=None)
        es = FakeEs(
            indexed={"gone": state(1)},
            failures=[{"id": "a", "status": 400, "reason": "strict_dynamic_mapping_exception"}],
        )
        with mock.patch.object(sync, "LOAD_CHUNK", 1), self.assertLogs(sync.logger, "ERROR"):
            with self.assertRaises(client.ElasticsearchError):
                sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(sorted(es.documents()), ["a", "b", "c"])
        self.assertEqual(es.deleted(), ["gone"])

    def test_row_deleted_while_syncing_is_not_counted(self):
        spec = replace(make_spec({"a": 1}), build_text=None, load_documents=lambda conn, ids: [])
        es = FakeEs()
        result = sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(result["indexed"], 0)
        self.assertEqual(es.batches, [])


class EmbeddingSyncTest(unittest.TestCase):
    def test_without_text_function_embedding_is_untouched(self):
        spec = replace(make_spec({"a": 2}, {"a": "글"}), build_text=None)
        es = FakeEs(indexed={"a": state(1)})
        embedder = FakeEmbedder()
        sync.sync(None, spec, es=es, embedder=embedder)
        self.assertEqual(embedder.texts, [])
        self.assertFalse(EMBEDDING_FIELDS & set(es.documents()["a"]))

    def test_changed_text_is_embedded(self):
        spec = make_spec({"a": 2, "b": 1}, {"a": "새 글", "b": "글"})
        es = FakeEs(indexed={"a": state(1, spec, "옛 글")})
        result = sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 2, "deleted": 0, "embedded": 2})
        self.assertEqual(es.documents()["a"]["embedding"], [3.0])
        self.assertEqual(es.documents()["a"]["embedding_hash"], sync.hash_text(spec, FakeEmbedder, "새 글"))

    def test_same_text_keeps_vector_without_calling(self):
        spec = make_spec({"a": 2}, {"a": "글"})
        es = FakeEs(indexed={"a": state(1, spec, "글")})
        embedder = FakeEmbedder(fail=True)
        result = sync.sync(None, spec, es=es, embedder=embedder)
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 0})
        self.assertEqual(embedder.texts, [])
        self.assertFalse(EMBEDDING_FIELDS & set(es.documents()["a"]))

    def test_failed_call_clears_old_vector_and_keeps_document(self):
        spec = make_spec({"a": 2}, {"a": "새 글"})
        es = FakeEs(indexed={"a": state(1, spec, "옛 글")})
        with self.assertLogs(sync.logger, "WARNING"):
            result = sync.sync(None, spec, es=es, embedder=FakeEmbedder(fail=True))
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 0})
        self.assertIsNone(es.documents()["a"]["embedding"])
        self.assertIsNone(es.documents()["a"]["embedding_hash"])

    def test_without_key_changed_text_clears_vector(self):
        spec = make_spec({"a": 2, "b": 1}, {"a": "새 글", "b": "글"})
        es = FakeEs(indexed={"a": state(1, spec, "옛 글"), "b": state(1)})
        sync.sync(None, spec, es=es, embedder=FakeEmbedder(is_configured=False))
        self.assertEqual(list(es.documents()), ["a"])
        self.assertIsNone(es.documents()["a"]["embedding"])
        self.assertIsNone(es.documents()["a"]["embedding_hash"])

    def test_document_without_vector_is_filled_next_time(self):
        spec = make_spec({"a": 1, "b": 1}, {"a": "글", "b": "글"})
        es = FakeEs(indexed={"a": state(1), "b": state(1, spec, "글")})
        result = sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 1})
        self.assertEqual(list(es.documents()), ["a"])

    def test_empty_text_is_never_sent(self):
        spec = make_spec({"a": 1, "b": 1}, {"a": "", "b": "글"})
        es = FakeEs()
        embedder = FakeEmbedder()
        result = sync.sync(None, spec, es=es, embedder=embedder)
        self.assertEqual(result["embedded"], 1)
        self.assertEqual(embedder.texts, ["글"])
        self.assertIsNone(es.documents()["a"]["embedding"])
        self.assertIsNotNone(es.documents()["a"]["embedding_hash"])

    def test_empty_text_is_not_retried(self):
        spec = make_spec({"a": 1}, {"a": ""})
        es = FakeEs(indexed={"a": state(1, spec, "")})
        sync.sync(None, spec, es=es, embedder=FakeEmbedder())
        self.assertEqual(es.batches, [])

    def test_new_text_version_embeds_everything_again(self):
        old = make_spec({"a": 1}, {"a": "글"})
        new = replace(old, text_version=2)
        es = FakeEs(indexed={"a": state(1, old, "글")})
        result = sync.sync(None, new, es=es, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 1})


class SearchStatesTest(unittest.TestCase):
    def test_reads_every_page(self):
        pages = [
            [
                {"_id": "a", "fields": {"updated_at": ["1"], "embedding_hash": ["h"]}, "sort": ["a"]},
                {"_id": "b", "sort": ["b"]},
            ],
            [{"_id": "c", "fields": {"updated_at": ["3"]}, "sort": ["c"]}],
        ]
        bodies = []

        def fake(method, path, body):
            bodies.append(dict(body))
            return {"hits": {"hits": pages[len(bodies) - 1]}}

        with mock.patch.object(client, "_send", fake):
            states = client.search_states("students", "user_id", page_size=2)
        self.assertEqual(
            states,
            {
                "a": {"version": 1, "embedding_hash": "h"},
                "b": {"version": None, "embedding_hash": None},
                "c": {"version": 3, "embedding_hash": None},
            },
        )
        self.assertEqual(bodies[0]["sort"], [{"user_id": "asc"}])
        self.assertNotIn("search_after", bodies[0])
        self.assertEqual(bodies[1]["search_after"], ["b"])


def mapping(name):
    return json.loads((INDICES_DIR / f"{name}.json").read_text(encoding="utf-8"))["mappings"]["properties"]


def student_document():
    return students.build_document(
        (
            "u1", "api_kim", "소개", "SEEKING", "DAEJEON", 16, 2, ["백엔드"], ["교육"], MOMENT, MOMENT,
            [{"id": "t1", "name": "Django", "aliases": ["장고"]}],
            [
                {
                    "id": "p1", "title": "도서 추천", "description": "설명", "role": "백엔드",
                    "url": None, "started_on": "2026-09-01", "ended_on": None,
                }
            ],
            [],
        )
    )


def post_document(withdrawn=False, nickname="vue_lee"):
    return recruitment_posts.build_document(
        (
            "r1", "제목", "설명", "OPEN", ["프론트엔드"], "u1", nickname, withdrawn, "c1", "해커톤",
            MOMENT, MOMENT, "HACKATHON", "https://example.com/c1", None, [{"id": "t1", "name": "Vue", "aliases": ["뷰"]}],
        )
    )


class DocumentTest(unittest.TestCase):
    def test_student_text_uses_introduction_and_projects_only(self):
        document = {
            "introduction": " 소개 ",
            "projects": [{"title": "제목", "description": "설명"}, {"title": "둘째", "description": None}],
            "github_repositories": [{"name": "repo", "description": "무시"}],
        }
        self.assertEqual(students.build_text(document), "소개\n제목\n설명\n둘째")
        self.assertEqual(students.build_text({"introduction": None, "projects": []}), "")

    def test_post_text_is_title_and_description(self):
        self.assertEqual(recruitment_posts.build_text({"title": "제목", "description": "본문"}), "제목\n본문")

    def test_student_values(self):
        document = student_document()
        self.assertEqual(document["technology_ids"], ["t1"])
        self.assertEqual(document["updated_at"], "2026-12-17T01:02:03.456Z")

    def test_post_carries_its_kind_and_the_contest_link(self):
        document = post_document()
        self.assertEqual((document["kind"], document["contest_url"]), ("HACKATHON", "https://example.com/c1"))
        self.assertIsNone(document["external_url"])
        self.assertEqual(document["technology_ids"], ["t1"])

    def test_post_author_is_hidden_after_withdrawal(self):
        self.assertEqual(post_document()["author"], {"user_id": "u1", "nickname": "vue_lee"})
        self.assertEqual(post_document(withdrawn=True)["author"], {"user_id": "u1", "nickname": "탈퇴한 사용자"})

    def test_post_author_without_a_nickname_is_shown_as_nameless(self):
        self.assertEqual(post_document(nickname=None)["author"], {"user_id": "u1", "nickname": "이름 없음"})
        self.assertEqual(post_document(withdrawn=True, nickname=None)["author"]["nickname"], "탈퇴한 사용자")

    @unittest.skipUnless(INDICES_DIR.is_dir(), "색인 정의 파일이 없는 환경")
    def test_documents_match_mappings(self):
        student = mapping("students")
        self.assertEqual(set(student_document()) | EMBEDDING_FIELDS, set(student))
        self.assertEqual(set(student_document()["projects"][0]), set(student["projects"]["properties"]))
        self.assertEqual(set(student_document()["technologies"][0]), set(student["technologies"]["properties"]))
        post = mapping("recruitment_posts")
        self.assertEqual(set(post_document()) | EMBEDDING_FIELDS, set(post))
        self.assertEqual(set(post_document()["author"]), set(post["author"]["properties"]))
        self.assertEqual(set(post_document()["technologies"][0]), set(post["technologies"]["properties"]))

    @unittest.skipUnless(INDICES_DIR.is_dir(), "색인 정의 파일이 없는 환경")
    def test_vector_dimensions_match_the_model(self):
        for name in ("students", "recruitment_posts"):
            self.assertEqual(mapping(name)["embedding"]["dims"], embedding.DIMENSIONS)


if __name__ == "__main__":
    unittest.main()
