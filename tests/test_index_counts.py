import os
import unittest

from helpers import read_json

from contests.models import Contest
from profiles.models import Profile
from recruitment.models import RecruitmentPost


def index_count(index):
    url = f"{os.environ['ELASTICSEARCH_URL'].rstrip('/')}/{index}/_count"
    status, body = read_json(url)
    if status != 200:
        raise AssertionError(f"{index} 색인을 셀 수 없다: {body}")
    return body["count"]


class IndexCountTest(unittest.TestCase):
    def test_contests(self):
        self.assertEqual(index_count("contests"), Contest.objects.count())

    def test_students(self):
        self.assertEqual(index_count("students"), Profile.objects.filter(user__deleted_at__isnull=True).count())

    def test_recruitment_posts(self):
        self.assertEqual(index_count("recruitment_posts"), RecruitmentPost.objects.count())
