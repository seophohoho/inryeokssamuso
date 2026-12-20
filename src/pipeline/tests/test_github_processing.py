import unittest
from datetime import date, datetime, timezone

from processors import github


def payload(id_=1, **changes):
    return {
        "id": id_,
        "name": "books",
        "description": "도서 추천",
        "language": "Python",
        "topics": ["django"],
        "html_url": "https://github.com/example-kim/books",
        "pushed_at": "2026-12-10T12:00:00Z",
        "fork": False,
        "archived": False,
        **changes,
    }


class RepositoryTest(unittest.TestCase):
    def test_maps_fields(self):
        rows, failed = github.build_repositories([payload()])
        self.assertEqual(failed, 0)
        self.assertEqual(
            rows[0],
            {
                "github_repo_id": 1,
                "name": "books",
                "description": "도서 추천",
                "primary_language": "Python",
                "topics": ["django"],
                "html_url": "https://github.com/example-kim/books",
                "pushed_at": datetime(2026, 12, 10, 12, tzinfo=timezone.utc),
                "is_fork": False,
                "is_archived": False,
            },
        )

    def test_missing_optional_values(self):
        rows, _ = github.build_repositories([payload(description=None, language=None, topics=None, pushed_at=None)])
        self.assertIsNone(rows[0]["description"])
        self.assertIsNone(rows[0]["primary_language"])
        self.assertEqual(rows[0]["topics"], [])
        self.assertIsNone(rows[0]["pushed_at"])

    def test_broken_items_are_skipped_and_counted(self):
        rows, failed = github.build_repositories(
            [payload(1), payload(2, name=None), payload(3, fork=None), payload(4, pushed_at="어제")]
        )
        self.assertEqual([row["github_repo_id"] for row in rows], [1])
        self.assertEqual(failed, 3)

    def test_same_repository_on_two_pages_is_one_row(self):
        rows, _ = github.build_repositories([payload(1), payload(1, name="renamed")])
        self.assertEqual([row["name"] for row in rows], ["renamed"])

    def test_forks_are_kept(self):
        rows, _ = github.build_repositories([payload(fork=True)])
        self.assertTrue(rows[0]["is_fork"])


class ContributionTest(unittest.TestCase):
    def test_keeps_zero_days(self):
        calendar = {
            "weeks": [
                {"contributionDays": [{"date": "2026-12-12", "contributionCount": 0}]},
                {"contributionDays": [{"date": "2026-12-13", "contributionCount": 4}]},
            ]
        }
        self.assertEqual(
            github.build_contributions(calendar), {date(2026, 12, 12): 0, date(2026, 12, 13): 4}
        )


class TechnologyTest(unittest.TestCase):
    def test_matches_names_and_aliases_without_case(self):
        lookup = github.build_technology_lookup({"Python": "t1", "Spring Boot": "t2"}, {"spring-boot": "Spring Boot"})
        repository = {"primary_language": "python", "topics": ["spring-boot", "Spring-Boot", "unknown"]}
        self.assertEqual(github.match_technologies(repository, lookup), ["t1", "t2"])

    def test_topics_that_differ_only_in_spelling_match_the_same_technology(self):
        lookup = github.build_technology_lookup(
            {"Next.js": "t1", "Spring Boot": "t2", "React Native": "t3", "ROS 2": "t4"}, {}
        )
        repository = {"primary_language": None, "topics": ["nextjs", "spring-boot", "SpringBoot", "react_native", "ros2"]}
        self.assertEqual(github.match_technologies(repository, lookup), ["t1", "t2", "t3", "t4"])

    def test_symbols_that_distinguish_technologies_are_kept(self):
        lookup = github.build_technology_lookup({"C": "t1", "C#": "t2", "C++": "t3"}, {})
        repository = {"primary_language": "C#", "topics": ["c++", "c"]}
        self.assertEqual(github.match_technologies(repository, lookup), ["t1", "t2", "t3"])

    def test_aliases_match_with_spelling_differences(self):
        lookup = github.build_technology_lookup({"React": "t1"}, {"ReactJS": "React"})
        self.assertEqual(github.match_technologies({"primary_language": None, "topics": ["react-js"]}, lookup), ["t1"])

    def test_no_language_and_no_topics(self):
        self.assertEqual(github.match_technologies({"primary_language": None, "topics": []}, {"python": "t1"}), [])

    def test_profile_takes_technologies_of_own_active_repositories_once(self):
        repositories = [
            {"is_fork": False, "is_archived": False, "technology_ids": ["t2", "t1"]},
            {"is_fork": False, "is_archived": False, "technology_ids": ["t1"]},
            {"is_fork": True, "is_archived": False, "technology_ids": ["t3"]},
            {"is_fork": False, "is_archived": True, "technology_ids": ["t4"]},
        ]
        self.assertEqual(github.pick_profile_technologies(repositories), ["t1", "t2"])


if __name__ == "__main__":
    unittest.main()
