import json
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from unittest import mock

from django.contrib.auth.hashers import make_password
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from contests.models import Contest, ContestRawItem
from profiles.models import Profile
from recruitment.models import RecruitmentPost

PASSWORD = "correct-horse-battery"


class ActivityLogTest(APITestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(ACTIVITY_LOG_DIR=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)

        now = timezone.now()
        self.user = User.objects.create(
            login_id="watcher",
            nickname="watcher",
            password=make_password(PASSWORD),
            mattermost_username="watcher",
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        Profile.objects.create(user=self.user, participation_status="SEEKING")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def events(self):
        return [
            json.loads(line) for path in sorted(self.folder.iterdir()) for line in path.read_text().splitlines()
        ]

    def only_event(self):
        events = self.events()
        self.assertEqual(1, len(events))
        return events[0]

    def make_contest(self):
        raw = ContestRawItem.objects.create(
            provider="GONGMOAVIEW", external_key="1", payload={}, collected_at=timezone.now()
        )
        return Contest.objects.create(
            raw_item=raw, source_title="t", source_url="https://example.com", is_dev_related=True
        )

    def make_post(self):
        return RecruitmentPost.objects.create(
            author=self.user, kind="PROJECT", title="블록체인 팀원", description="d", status="OPEN"
        )

    def test_login_is_recorded(self):
        response = APIClient().post(
            "/api/v1/auth/sessions", {"login_id": "watcher", "password": PASSWORD}, format="json"
        )

        self.assertEqual(200, response.status_code)
        event = self.only_event()
        self.assertEqual(("LOGIN", str(self.user.pk), "WEB"), (event["kind"], event["user_id"], event["mode"]))
        self.assertEqual([None] * 3, [event["target_id"], event["keyword"], event["result_count"]])

    def test_failed_login_is_not_recorded(self):
        APIClient().post("/api/v1/auth/sessions", {"login_id": "watcher", "password": "wrong"}, format="json")

        self.assertEqual([], self.events())

    def test_views_are_recorded_with_their_target(self):
        contest, post = self.make_contest(), self.make_post()

        for path in (f"contests/{contest.pk}", f"recruitment-posts/{post.pk}", f"students/{self.user.pk}"):
            response = self.client.get(f"/api/v1/{path}", headers={"X-Client-Mode": "METAVERSE"})
            self.assertEqual(200, response.status_code)

        self.assertEqual(
            [
                ("CONTEST_VIEW", str(contest.pk), "METAVERSE"),
                ("POST_VIEW", str(post.pk), "METAVERSE"),
                ("STUDENT_VIEW", str(self.user.pk), "METAVERSE"),
            ],
            [(event["kind"], event["target_id"], event["mode"]) for event in self.events()],
        )

    def test_missing_targets_are_not_recorded(self):
        for path in ("contests", "recruitment-posts", "students"):
            self.assertEqual(404, self.client.get(f"/api/v1/{path}/{uuid.uuid4()}").status_code)

        self.assertEqual([], self.events())

    def test_searches_are_recorded_with_their_result_count(self):
        self.make_post()
        with (
            mock.patch("contests.selectors.search_contests", return_value=([], 0)),
            mock.patch("profiles.student_selectors.search_students", return_value=([], 7)),
        ):
            for path in ("contests", "recruitment-posts", "students"):
                response = self.client.get(f"/api/v1/{path}", {"keyword": " 블록체인 "})
                self.assertEqual(200, response.status_code)

        self.assertEqual(
            [("CONTEST_SEARCH", "블록체인", 0), ("POST_SEARCH", "블록체인", 1), ("STUDENT_SEARCH", "블록체인", 7)],
            [(event["kind"], event["keyword"], event["result_count"]) for event in self.events()],
        )

    def test_browsing_without_a_keyword_is_not_a_search(self):
        for params in ({}, {"keyword": ""}, {"keyword": "  "}):
            self.assertEqual(200, self.client.get("/api/v1/recruitment-posts", params).status_code)

        self.assertEqual([], self.events())

    def test_unknown_mode_becomes_web(self):
        self.client.get(f"/api/v1/students/{self.user.pk}", headers={"X-Client-Mode": "PHONE"})

        self.assertEqual("WEB", self.only_event()["mode"])

    def test_file_is_named_after_the_utc_minute(self):
        moment = datetime.fromisoformat("2026-12-22T09:05:59+09:00")
        with mock.patch("activity.services.timezone.now", return_value=moment):
            self.client.get(f"/api/v1/students/{self.user.pk}")

        self.assertEqual(["20261222T0005.jsonl"], [path.name for path in self.folder.iterdir()])
        self.assertEqual("2026-12-22T00:05:59+00:00", self.only_event()["occurred_at"])

    def test_response_survives_a_log_that_cannot_be_written(self):
        with (
            override_settings(ACTIVITY_LOG_DIR=str(self.folder / "missing")),
            self.assertLogs("activity.services", "ERROR"),
        ):
            response = self.client.get(f"/api/v1/students/{self.user.pk}")

        self.assertEqual(200, response.status_code)

    def test_nothing_is_recorded_without_a_folder(self):
        with override_settings(ACTIVITY_LOG_DIR=""):
            response = self.client.get(f"/api/v1/students/{self.user.pk}")

        self.assertEqual(200, response.status_code)
        self.assertEqual([], self.events())
