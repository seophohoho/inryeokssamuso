import unittest
import uuid
from datetime import date

from helpers import VIEWER_LOGIN_ID, api_get, issue_token

from django.utils import timezone

from accounts.models import User
from contests.models import Contest
from profiles.models import Profile, ProfileProject
from recruitment.models import RecruitmentPost
from technologies.models import Technology


class BoardMixin:
    path = None
    id_key = "id"
    page_params = {}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.token = issue_token()
        cls.viewer = User.objects.get(login_id=VIEWER_LOGIN_ID)

    def get(self, path, expected=200, **params):
        status, body = api_get(path, self.token, **params)
        self.assertEqual(status, expected, body)
        return body

    def listing(self, **params):
        body = self.get(self.path, **params)
        return body["data"]["items"], body["meta"]["total"]

    def found(self, **params):
        items, total = self.listing(**params)
        self.assertTrue(items, f"결과가 없다: {params}")
        self.assertGreaterEqual(total, len(items))
        return items

    def ids(self, **params):
        return [item[self.id_key] for item in self.listing(**params)[0]]

    def test_requires_login(self):
        status, body = api_get(self.path)
        self.assertEqual(status, 401, body)

    def test_pages_do_not_overlap(self):
        first = self.ids(page=1, size=5, **self.page_params)
        second = self.ids(page=2, size=5, **self.page_params)
        self.assertEqual(len(first), 5)
        self.assertEqual(len(second), 5)
        self.assertFalse(set(first) & set(second))

    def test_rejects_too_large_size(self):
        self.get(self.path, expected=400, size=101)

    def test_detail_of_first_item(self):
        first = self.ids(size=1)[0]
        detail = self.get(f"{self.path}/{first}")["data"]
        self.assertEqual(detail[self.id_key], first)

    def test_unknown_id_is_not_found(self):
        self.get(f"{self.path}/{uuid.uuid4()}", expected=404)


class RecruitmentPostBoardTest(BoardMixin, unittest.TestCase):
    path = "/recruitment-posts"

    def test_default_lists_open_posts(self):
        items, total = self.listing()
        self.assertEqual(total, RecruitmentPost.objects.filter(status="OPEN").count())
        self.assertEqual({item["status"] for item in items}, {"OPEN"})

    def test_filter_status(self):
        items = self.found(status="CLOSED")
        self.assertEqual({item["status"] for item in items}, {"CLOSED"})

    def test_filter_role(self):
        for item in self.found(role="백엔드"):
            self.assertIn("백엔드", item["roles"])

    def test_filter_technology(self):
        technology = str(Technology.objects.get(name="Python").pk)
        for item in self.found(technology_ids=technology):
            self.assertIn(technology, [row["id"] for row in item["technologies"]])

    def test_filter_contest(self):
        post = RecruitmentPost.objects.filter(status="OPEN", contest__isnull=False).first()
        self.assertIsNotNone(post, "공모전에 연결된 모집글이 없다. 공모전을 먼저 수집한다.")
        contest_id = str(post.contest_id)
        for item in self.found(contest_id=contest_id):
            self.assertEqual(item["contest_id"], contest_id)

    def test_keyword(self):
        ids = [item["id"] for item in self.found(keyword="python")]
        for post in RecruitmentPost.objects.filter(pk__in=ids):
            self.assertIn("python", f"{post.title} {post.description}".lower())

    def test_keyword_without_match(self):
        self.assertEqual(self.listing(keyword="없는검색어zzz"), ([], 0))

    def test_sort_by_created_at(self):
        latest = [item["created_at"] for item in self.found(sort="latest")]
        oldest = [item["created_at"] for item in self.found(sort="oldest")]
        self.assertEqual(latest, sorted(latest, reverse=True))
        self.assertEqual(oldest, sorted(oldest))

    def test_choices(self):
        data = self.get("/choices")["data"]
        for name in ("post_roles", "student_roles", "interest_domains"):
            self.assertTrue(data[name], name)


class StudentBoardTest(BoardMixin, unittest.TestCase):
    path = "/students"
    id_key = "user_id"

    def test_default_lists_everyone_but_viewer(self):
        _, total = self.listing()
        others = Profile.objects.filter(user__deleted_at__isnull=True).exclude(user=self.viewer)
        self.assertEqual(total, others.count())
        self.assertNotIn(str(self.viewer.pk), self.ids(size=100))

    def test_filter_exact_fields(self):
        cases = {"participation_status": "SEEKING", "campus": "DAEJEON", "cohort": 16, "class_no": 1}
        for name, value in cases.items():
            with self.subTest(name):
                for item in self.found(**{name: value}):
                    self.assertEqual(item[name], value)

    def test_filter_desired_role(self):
        for item in self.found(desired_role="백엔드"):
            self.assertIn("백엔드", item["desired_roles"])

    def test_filter_interest_domain(self):
        for item in self.found(interest_domain="인공지능"):
            self.assertIn("인공지능", item["interest_domains"])

    def test_filter_technology(self):
        technology = str(Technology.objects.get(name="Python").pk)
        for item in self.found(technology_ids=technology):
            self.assertIn(technology, [row["id"] for row in item["technologies"]])

    def test_keyword(self):
        ids = [item["user_id"] for item in self.found(keyword="python")]
        for profile in Profile.objects.filter(user_id__in=ids).select_related("user"):
            texts = [profile.user.nickname, profile.introduction or ""]
            for project in ProfileProject.objects.filter(profile=profile):
                texts += [project.title, project.description]
            self.assertIn("python", " ".join(texts).lower())

    def test_keyword_without_match(self):
        self.assertEqual(self.listing(keyword="없는검색어zzz"), ([], 0))


class ContestBoardTest(BoardMixin, unittest.TestCase):
    path = "/contests"
    page_params = {"dev_only": "false"}

    def test_default_lists_dev_contests(self):
        _, total = self.listing()
        self.assertEqual(total, Contest.objects.filter(is_dev_related=True).count())

    def test_all_contests(self):
        _, total = self.listing(dev_only="false")
        self.assertEqual(total, Contest.objects.count())

    def test_filter_kind(self):
        kind = self.found()[0]["kind"]
        for item in self.found(kind=kind):
            self.assertEqual(item["kind"], kind)

    def test_open_only(self):
        today = timezone.localdate()
        items, total = self.listing(open_only="true", size=100)
        self.assertEqual(total, Contest.objects.filter(is_dev_related=True, apply_ends_on__gte=today).count())
        for item in items:
            self.assertGreaterEqual(date.fromisoformat(item["apply_ends_on"]), today)

    def test_sort_deadline(self):
        today = timezone.localdate()

        def order(item):
            if not item["apply_ends_on"]:
                return 2, date.max
            ends_on = date.fromisoformat(item["apply_ends_on"])
            return int(ends_on < today), ends_on

        keys = [order(item) for item in self.found(sort="deadline", size=100)]
        self.assertEqual(keys, sorted(keys))

    def test_keyword(self):
        word = max(self.found()[0]["source_title"].split(), key=len)
        self.found(keyword=word)

    def test_keyword_without_match(self):
        self.assertEqual(self.listing(keyword="qzxvbnmzzz"), ([], 0))
