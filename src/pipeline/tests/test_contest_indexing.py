import unittest
from datetime import date, datetime, timedelta, timezone

from indexers import client, contests, repository

KST = timezone(timedelta(hours=9))


class FakeEs:
    def __init__(self, exists=True, indexed=None, failures=()):
        self.exists = exists
        self.indexed = indexed or {}
        self.failures = list(failures)
        self.actions = []

    def index_exists(self, index):
        return self.exists

    def search_versions(self, index):
        return self.indexed

    def bulk(self, actions):
        self.actions = actions
        return self.failures


class FakeRepo:
    def __init__(self, alive):
        self.alive = alive
        self.loaded = []

    def load_versions(self, conn):
        return self.alive

    def load_documents(self, conn, ids):
        self.loaded.extend(ids)
        return [{"id": id_, "source_title": id_} for id_ in ids]


def kinds(es):
    return [next(iter(action[0])) for action in es.actions]


class SyncTest(unittest.TestCase):
    def test_new_changed_and_removed_documents(self):
        es = FakeEs(indexed={"a": 1, "b": 1, "gone": 5})
        repo = FakeRepo({"a": 1, "b": 2, "c": 3})
        result = contests.sync(None, es=es, repo=repo)
        self.assertEqual(result, {"indexed": 2, "deleted": 1})
        self.assertEqual(sorted(repo.loaded), ["b", "c"])
        self.assertEqual(kinds(es), ["update", "update", "delete"])
        update = es.actions[0]
        self.assertTrue(update[1]["doc_as_upsert"])
        self.assertNotIn("embedding", update[1]["doc"])
        self.assertEqual(es.actions[-1][0]["delete"]["_id"], "gone")

    def test_unchanged_documents_are_skipped(self):
        es = FakeEs(indexed={"a": 1})
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 1}))
        self.assertEqual(result, {"indexed": 0, "deleted": 0})
        self.assertEqual(es.actions, [])

    def test_missing_version_in_index_is_reindexed(self):
        es = FakeEs(indexed={"a": None})
        result = contests.sync(None, es=es, repo=FakeRepo({"a": 1}))
        self.assertEqual(result["indexed"], 1)

    def test_missing_index_stops_before_writing(self):
        es = FakeEs(exists=False)
        with self.assertRaises(client.ElasticsearchError):
            contests.sync(None, es=es, repo=FakeRepo({"a": 1}))
        self.assertEqual(es.actions, [])

    def test_failed_documents_raise(self):
        es = FakeEs(failures=[{"id": "a", "status": 400, "reason": "mapper_parsing_exception"}])
        with self.assertRaises(client.ElasticsearchError):
            contests.sync(None, es=es, repo=FakeRepo({"a": 1}))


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
            [{"id": "t1", "name": "Python"}],
        )
        document = repository.build_document(row)
        self.assertEqual(document["apply_starts_on"], "2026-12-14")
        self.assertIsNone(document["apply_ends_on"])
        self.assertEqual(document["technology_ids"], ["t1"])
        self.assertEqual(
            set(document),
            {
                "id", "source_title", "summary", "source_description", "kind",
                "is_dev_related", "organizer", "apply_starts_on", "apply_ends_on",
                "source_published_at", "created_at", "updated_at", "technology_ids",
                "technologies",
            },
        )


if __name__ == "__main__":
    unittest.main()
