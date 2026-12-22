import unittest
from datetime import date, datetime, timedelta, timezone

from unittest import mock

from indexers import client, contests, embedding, repository

KST = timezone(timedelta(hours=9))


class FakeEs:
    def __init__(self, exists=True, indexed=None, failures=(), missing=()):
        self.exists = exists
        self.indexed = indexed or {}
        self.missing = list(missing)
        self.failures = list(failures)
        self.actions = []

    def index_exists(self, index):
        return self.exists

    def search_versions(self, index):
        return self.indexed

    def search_missing_embedding(self, index, filters=None):
        self.missing_filters = filters
        return self.missing

    def bulk(self, actions):
        self.actions = actions
        return self.failures


class FakeRepo:
    def __init__(self, alive, dev=None):
        self.alive = alive
        self.dev = dev or {}
        self.loaded = []

    def load_versions(self, conn):
        return self.alive

    def load_documents(self, conn, ids):
        self.loaded.extend(ids)
        return [{"id": id_, "source_title": id_, "is_dev_related": self.dev.get(id_, True)} for id_ in ids]


class FakeEmbedder:
    EmbeddingError = embedding.EmbeddingError
    build_text = staticmethod(embedding.build_text)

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


def kinds(es):
    return [next(iter(action[0])) for action in es.actions]


class SyncTest(unittest.TestCase):
    def test_new_changed_and_removed_documents(self):
        es = FakeEs(indexed={"a": 1, "b": 1, "gone": 5})
        repo = FakeRepo({"a": 1, "b": 2, "c": 3})
        result = contests.sync(None, es=es, repo=repo, embedder=FakeEmbedder(False))
        self.assertEqual(result, {"indexed": 2, "deleted": 1, "embedded": 0})
        self.assertEqual(sorted(repo.loaded), ["b", "c"])
        self.assertEqual(kinds(es), ["update", "update", "delete"])
        update = es.actions[0]
        self.assertTrue(update[1]["doc_as_upsert"])
        self.assertNotIn("embedding", update[1]["doc"])
        self.assertEqual(es.actions[-1][0]["delete"]["_id"], "gone")

    def test_unchanged_documents_are_skipped(self):
        es = FakeEs(indexed={"a": 1})
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=FakeEmbedder(False))
        self.assertEqual(result, {"indexed": 0, "deleted": 0, "embedded": 0})
        self.assertEqual(es.actions, [])

    def test_missing_version_in_index_is_reindexed(self):
        es = FakeEs(indexed={"a": None})
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=FakeEmbedder(False))
        self.assertEqual(result["indexed"], 1)

    def test_missing_index_stops_before_writing(self):
        es = FakeEs(exists=False)
        with self.assertRaises(client.ElasticsearchError):
            contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=FakeEmbedder(False))
        self.assertEqual(es.actions, [])

    def test_failed_documents_raise(self):
        es = FakeEs(failures=[{"id": "a", "status": 400, "reason": "mapper_parsing_exception"}])
        with self.assertRaises(client.ElasticsearchError):
            contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=FakeEmbedder(False))


class EmbeddingSyncTest(unittest.TestCase):
    def test_changed_documents_get_embeddings(self):
        es = FakeEs(indexed={"a": 1})
        embedder = FakeEmbedder()
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 2, "b": 1}), embedder=embedder)
        self.assertEqual(result, {"indexed": 2, "deleted": 0, "embedded": 2})
        self.assertEqual(len(embedder.texts), 2)
        for action in es.actions:
            self.assertIn("embedding", action[1]["doc"])
            self.assertIsNotNone(action[1]["doc"]["embedding"])

    def test_documents_without_embedding_are_backfilled(self):
        es = FakeEs(indexed={"a": 1, "b": 1}, missing=["b", "gone"])
        repo = FakeRepo({"a": 1, "b": 1})
        result = contests.sync(None, es=es, repo=repo, embedder=FakeEmbedder())
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 1})
        self.assertEqual(repo.loaded, ["b"])

    def test_only_dev_related_documents_are_embedded(self):
        es = FakeEs(indexed={})
        embedder = FakeEmbedder()
        repo = FakeRepo({"dev": 1, "other": 1, "pending": 1}, dev={"other": False, "pending": None})
        result = contests.sync(None, es=es, repo=repo, embedder=embedder)
        self.assertEqual(result, {"indexed": 3, "deleted": 0, "embedded": 1})
        self.assertEqual(len(embedder.texts), 1)
        docs = {action[0]["update"]["_id"]: action[1]["doc"] for action in es.actions}
        self.assertIsNotNone(docs["dev"]["embedding"])
        self.assertIsNone(docs["other"]["embedding"])
        self.assertIsNone(docs["pending"]["embedding"])

    def test_embedding_is_cleared_when_a_document_becomes_unrelated(self):
        es = FakeEs(indexed={"a": 1})
        embedder = FakeEmbedder()
        contests.sync(None, es=es, repo=FakeRepo({"a": 2}, dev={"a": False}), embedder=embedder)
        self.assertEqual(embedder.texts, [])
        self.assertIsNone(es.actions[0][1]["doc"]["embedding"])

    def test_backfill_only_looks_for_dev_related_documents(self):
        es = FakeEs(indexed={"a": 1}, missing=[])
        contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=FakeEmbedder())
        self.assertEqual(es.missing_filters, [{"term": {"is_dev_related": True}}])

    def test_all_unrelated_batch_makes_no_embedding_call(self):
        es = FakeEs(indexed={})
        embedder = FakeEmbedder()
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 1, "b": 1}, dev={"a": False, "b": False}), embedder=embedder)
        self.assertEqual(result["embedded"], 0)
        self.assertEqual(embedder.texts, [])

    def test_unchanged_documents_with_embedding_are_not_embedded_again(self):
        es = FakeEs(indexed={"a": 1})
        embedder = FakeEmbedder()
        contests.sync(None, es=es, repo=FakeRepo({"a": 1}), embedder=embedder)
        self.assertEqual(embedder.texts, [])
        self.assertEqual(es.actions, [])

    def test_embedding_failure_still_indexes_and_clears_vector(self):
        es = FakeEs(indexed={"a": 1})
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 2}), embedder=FakeEmbedder(fail=True))
        self.assertEqual(result, {"indexed": 1, "deleted": 0, "embedded": 0})
        self.assertIsNone(es.actions[0][1]["doc"]["embedding"])

    def test_without_key_documents_are_indexed_without_touching_embedding(self):
        es = FakeEs(indexed={"a": 1}, missing=["a"])
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 2}), embedder=FakeEmbedder(False))
        self.assertEqual(result["embedded"], 0)
        self.assertNotIn("embedding", es.actions[0][1]["doc"])


class EmbeddingTest(unittest.TestCase):
    def test_build_text_skips_empty_parts(self):
        document = {
            "source_title": "AX 해커톤", "organizer": "주최사", "kind": "HACKATHON", "summary": None,
            "source_description": "설명", "technologies": [{"id": "1", "name": "Python"}],
        }
        self.assertEqual(
            embedding.build_text(document),
            "제목: AX 해커톤\n주최: 주최사\n종류: 해커톤\n기술: Python\n설명: 설명",
        )

    def test_build_text_is_truncated(self):
        text = embedding.build_text({"source_title": "가" * 10000})
        self.assertEqual(len(text), embedding.MAX_CHARS)

    def test_embed_orders_by_index_and_batches(self):
        calls = []

        def fake(texts, timeout=60):
            calls.append(len(texts))
            return [{"index": i, "embedding": [float(i)] * embedding.DIMENSIONS} for i in reversed(range(len(texts)))]

        with mock.patch.object(embedding, "_request", fake), mock.patch.object(embedding, "BATCH_SIZE", 2):
            vectors = embedding.embed(["a", "b", "c"])
        self.assertEqual(calls, [2, 1])
        self.assertEqual([vector[0] for vector in vectors], [0.0, 1.0, 0.0])

    def test_embed_rejects_wrong_dimensions(self):
        rows = [{"index": 0, "embedding": [0.1, 0.2]}]
        with mock.patch.object(embedding, "_request", lambda texts, timeout=60: rows):
            with self.assertRaises(embedding.EmbeddingError):
                embedding.embed(["a"])

    def test_embed_wraps_network_errors(self):
        import urllib.error

        def broken(texts, timeout=60):
            raise urllib.error.URLError("down")

        with mock.patch.object(embedding, "_request", broken):
            with self.assertRaises(embedding.EmbeddingError):
                embedding.embed(["a"])


class RepositoryTest(unittest.TestCase):
    def test_millis_truncate_microseconds(self):
        value = datetime(2026, 12, 15, 16, 41, 53, 892977, tzinfo=KST)
        self.assertEqual(repository.to_millis(value), 1797320513892)
        self.assertEqual(repository.to_iso(value), "2026-12-15T07:41:53.892Z")

    def test_build_document_matches_index_fields(self):
        moment = datetime(2026, 12, 15, 16, 41, 53, 892977, tzinfo=KST)
        row = (
            "id1", "제목", None, "설명", "HACKATHON", True, "주최",
            date(2026, 12, 14), None, moment, moment, moment,
            "https://www.gongmoaview.com/contests/1", ["대학생"], "기획/아이디어", ["AI/데이터"],
            "전국·온라인", "전국", "2026.12.01 ~ 2027.02.28", "상금 100만원",
            [{"id": "t1", "name": "Python", "aliases": ["파이썬"]}],
        )
        document = repository.build_document(row)
        self.assertEqual(document["apply_starts_on"], "2026-12-14")
        self.assertIsNone(document["apply_ends_on"])
        self.assertEqual(document["technology_ids"], ["t1"])
        self.assertEqual(document["eligibility"], ["대학생"])
        self.assertEqual(document["region"], "전국")
        self.assertEqual(
            set(document),
            {
                "id", "source_title", "summary", "source_description", "kind",
                "is_dev_related", "organizer", "apply_starts_on", "apply_ends_on",
                "source_published_at", "created_at", "updated_at", "technology_ids",
                "technologies", "source_url", "eligibility", "field_raw", "field",
                "region_raw", "region", "activity_period", "prize",
            },
        )


if __name__ == "__main__":
    unittest.main()
