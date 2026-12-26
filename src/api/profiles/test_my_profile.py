import threading
import uuid
from datetime import timedelta
from importlib import import_module
from unittest import mock

from cryptography.fernet import Fernet
from django.apps import apps
from django.db import connection
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from common.exceptions import ApiError
from github_data import crypto
from github_data.models import GithubAccount, GithubAuthorization
from metaverse.models import StudySession
from profiles import services
from profiles import choices
from profiles.models import Profile, ProfileProject, ProfileTechnology
from profiles.serializers import INTRODUCTION_MAX_LENGTH, PROJECT_DESCRIPTION_MAX_LENGTH, TAG_MAX_COUNT, TAG_MAX_LENGTH
from technologies.models import Technology

study_minutes = import_module("profiles.migrations.0005_profile_study_minutes")

PROFILE_PATH = "/api/v1/me/profile"
PROJECTS_PATH = "/api/v1/me/profile/projects"
ONBOARDING_PATH = "/api/v1/me/onboarding"
LONG_AGO = timedelta(days=1)
TOKEN_KEY = Fernet.generate_key().decode()

PROJECT = {
    "title": "도서 추천 서비스",
    "description": "추천 API를 만들었습니다.",
    "role": "백엔드",
    "url": "https://github.com/example/books",
    "started_on": "2026-09-01",
    "ended_on": "2026-10-20",
}


def make_user(name="student", with_profile=True, **profile):
    now = timezone.now()
    user = User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )
    if with_profile:
        Profile.objects.create(user=user, **{"participation_status": "SEEKING", **profile})
    return user


def profile_body(**changes):
    return {
        "introduction": "API 설계를 좋아합니다.",
        "participation_status": "SEEKING",
        "desired_roles": ["백엔드"],
        "interest_domains": ["교육", "데이터"],
        "technology_ids": [],
        **changes,
    }


class ApiCase(APITestCase):
    def setUp(self):
        self.user = make_user(campus="DAEJEON", cohort=16, class_no=2)
        self.client = self.client_of(self.user)
        self.django = Technology.objects.create(name="테스트 Django")
        self.vue = Technology.objects.create(name="테스트 Vue")

    def client_of(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def send(self, method, path, body=None):
        return getattr(self.client, method)(path, body, format="json")

    def detail(self):
        return self.client.get(PROFILE_PATH).data["data"]

    def assert_error(self, response, status, code, field=None):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)
        if field is not None:
            self.assertIn(field, response.data["error"]["fields"])

    def assert_touched(self, action):
        before = timezone.now() - LONG_AGO
        Profile.objects.filter(user=self.user).update(updated_at=before)
        response = action()
        self.assertLess(response.status_code, 300, response.data)
        self.assertGreater(Profile.objects.get(user=self.user).updated_at, before)


class LoginRequiredTest(APITestCase):
    def test_all_endpoints_need_login(self):
        for method, path in [
            ("get", PROFILE_PATH),
            ("put", PROFILE_PATH),
            ("patch", PROFILE_PATH),
            ("post", PROJECTS_PATH),
            ("put", f"{PROJECTS_PATH}/{uuid.uuid4()}"),
            ("delete", f"{PROJECTS_PATH}/{uuid.uuid4()}"),
        ]:
            response = getattr(self.client, method)(path, {}, format="json")
            self.assertEqual(response.status_code, 401, path)


class FillStudyMinutesTest(APITestCase):
    def study(self, user, seconds, **values):
        started_at = timezone.now() - timedelta(days=1)
        ended = {"ended_at": started_at + timedelta(seconds=seconds)} if not values else values
        StudySession.objects.create(user=user, started_at=started_at, **ended)

    def test_past_studies_are_summed_like_new_ones(self):
        studied, idle = make_user("studied"), make_user("idle")
        for seconds in (59, 119, 3600):
            self.study(studied, seconds)
        self.study(studied, 0, discarded_at=timezone.now())
        self.study(studied, 0, ended_at=None)
        self.study(make_user("no_profile", with_profile=False), 600)
        study_minutes.fill(apps, None)
        self.assertEqual(Profile.objects.get(user=studied).study_minutes, 61)
        self.assertEqual(Profile.objects.get(user=idle).study_minutes, 0)


class PutProfileTest(ApiCase):
    def put(self, **changes):
        return self.send("put", PROFILE_PATH, profile_body(**changes))

    def test_everything_is_replaced_and_read_back(self):
        response = self.put(
            participation_status="IN_TEAM",
            campus="DAEJEON",
            cohort=17,
            class_no=4,
            technology_ids=[str(self.django.pk)],
        )
        self.assertEqual(response.status_code, 200, response.data)
        data = self.detail()
        self.assertEqual(response.data["data"], data)
        self.assertEqual(data["introduction"], "API 설계를 좋아합니다.")
        self.assertEqual(data["participation_status"], "IN_TEAM")
        self.assertEqual((data["campus"], data["cohort"], data["class_no"]), ("DAEJEON", 17, 4))
        self.assertEqual(data["desired_roles"], ["백엔드"])
        self.assertEqual(data["interest_domains"], ["교육", "데이터"])
        self.assertEqual(data["technologies"], [{"id": str(self.django.pk), "name": "테스트 Django", "aliases": []}])

    def test_missing_affiliation_is_cleared(self):
        self.put()
        data = self.detail()
        self.assertEqual((data["campus"], data["cohort"], data["class_no"]), (None, None, None))

    def test_study_minutes_survive_and_cannot_be_written(self):
        Profile.objects.filter(user=self.user).update(study_minutes=754)
        self.put(study_minutes=9999)
        self.send("patch", PROFILE_PATH, {"study_minutes": 9999, "participation_status": "IN_TEAM"})
        self.assertEqual(self.detail()["study_minutes"], 754)

    def test_projects_survive(self):
        self.send("post", PROJECTS_PATH, PROJECT)
        self.put()
        self.assertEqual(len(self.detail()["projects"]), 1)

    def test_every_required_field_is_checked(self):
        for field in profile_body():
            body = profile_body()
            del body[field]
            self.assert_error(self.send("put", PROFILE_PATH, body), 400, "VALIDATION_ERROR", field)

    def test_missing_profile_is_created_and_onboarded(self):
        newcomer = make_user("newcomer", with_profile=False)
        self.client = self.client_of(newcomer)
        self.assertEqual(self.put().status_code, 200)
        self.assertIsNotNone(Profile.objects.get(user=newcomer).onboarded_at)

    def test_existing_profile_keeps_its_onboarding_state(self):
        self.put()
        self.assertIsNone(Profile.objects.get(user=self.user).onboarded_at)

    def test_empty_introduction_becomes_null(self):
        self.put(introduction="  ")
        self.assertIsNone(self.detail()["introduction"])

    def test_repeated_tags_are_saved_once(self):
        self.put(desired_roles=["백엔드", " 백엔드 ", "데이터"], interest_domains=["교육", "교육"])
        data = self.detail()
        self.assertEqual(data["desired_roles"], ["백엔드", "데이터"])
        self.assertEqual(data["interest_domains"], ["교육"])

    def test_limits(self):
        self.assertEqual(self.put(introduction="가" * INTRODUCTION_MAX_LENGTH).status_code, 200)
        self.assert_error(
            self.put(introduction="가" * (INTRODUCTION_MAX_LENGTH + 1)), 400, "VALIDATION_ERROR", "introduction"
        )
        for field in ("desired_roles", "interest_domains"):
            full = [f"{number}" for number in range(TAG_MAX_COUNT)]
            self.assertEqual(self.put(**{field: full}).status_code, 200)
            self.assert_error(self.put(**{field: [*full, "하나 더"]}), 400, "VALIDATION_ERROR", field)
            self.assertEqual(self.put(**{field: ["가" * TAG_MAX_LENGTH]}).status_code, 200)
            self.assert_error(
                self.put(**{field: ["가" * (TAG_MAX_LENGTH + 1)]}), 400, "VALIDATION_ERROR", f"{field}.0"
            )


def authorize_github(user, github_user_id=1234, login="example-kim"):
    GithubAuthorization.objects.update_or_create(
        user=user,
        defaults={
            "github_user_id": github_user_id,
            "login": login,
            "access_token_encrypted": crypto.encrypt("token"),
            "expires_at": timezone.now() + timedelta(minutes=30),
        },
    )


@override_settings(GITHUB_TOKEN_ENCRYPTION_KEY=TOKEN_KEY)
class PutProfileGithubTest(ApiCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch("github_data.oauth.revoke_grant")
        self.revoke_grant = patcher.start()
        self.addCleanup(patcher.stop)

    def put(self, **changes):
        with self.captureOnCommitCallbacks(execute=True):
            return self.send("put", PROFILE_PATH, profile_body(**changes))

    def link(self, github_user_id=1234, login="example-kim", **more):
        authorize_github(self.user, github_user_id, login)
        with mock.patch("github_data.airflow.request_collection") as self.request_collection:
            return self.put(github="connect", github_consent=True, **more)

    def account(self):
        return GithubAccount.objects.filter(user=self.user).first()

    def introduction(self):
        return Profile.objects.get(user=self.user).introduction

    def test_authorized_account_is_linked_with_the_profile(self):
        response = self.link(introduction="새 소개")
        self.assertEqual(response.status_code, 200, response.data)
        account = self.account()
        self.assertEqual((account.login, account.github_user_id), ("example-kim", 1234))
        self.request_collection.assert_called_once_with(account.pk)
        self.assertEqual(self.introduction(), "새 소개")

    def test_consent_is_required(self):
        authorize_github(self.user)
        self.assert_error(self.put(github="connect"), 400, "VALIDATION_ERROR", "github_consent")
        self.assertIsNone(self.account())

    def test_patch_leaves_the_link_alone(self):
        self.link()
        response = self.send("patch", PROFILE_PATH, {"github": "disconnect"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.account().login, "example-kim")

    def test_unknown_action_is_refused(self):
        self.assert_error(self.put(github="example-kim"), 400, "VALIDATION_ERROR", "github")

    def test_without_authorization_saves_nothing(self):
        response = self.put(github="connect", github_consent=True, introduction="새 소개")
        self.assert_error(response, 400, "GITHUB_AUTHORIZATION_REQUIRED")
        self.assertIsNone(self.introduction())
        self.assertIsNone(self.account())

    def test_account_of_another_user_saves_nothing(self):
        GithubAccount.objects.create(
            user=make_user("other"), login="example-kim", github_user_id=1234, consented_at=timezone.now()
        )
        self.assert_error(self.link(introduction="새 소개"), 409, "GITHUB_ALREADY_LINKED")
        self.assertIsNone(self.introduction())
        self.assertIsNone(self.account())

    def test_other_account_replaces_the_link(self):
        self.link()
        self.assertEqual(self.link(5678, "example-lee").status_code, 200)
        account = self.account()
        self.assertEqual((account.login, account.github_user_id), ("example-lee", 5678))

    def test_disconnect_unlinks(self):
        self.link()
        self.assertEqual(self.put(github="disconnect").status_code, 200)
        self.assertIsNone(self.account())
        self.revoke_grant.assert_called_once_with("token")

    def test_disconnect_without_a_link_changes_nothing(self):
        self.assertEqual(self.put(github="disconnect").status_code, 200)
        self.assertIsNone(self.account())

    def test_missing_action_keeps_the_link(self):
        self.link()
        self.assertEqual(self.put().status_code, 200)
        self.assertEqual(self.account().login, "example-kim")
        self.revoke_grant.assert_not_called()


class PatchProfileTest(ApiCase):
    def test_only_status_changes(self):
        self.send(
            "put",
            PROFILE_PATH,
            profile_body(campus="DAEJEON", cohort=16, class_no=2, technology_ids=[str(self.django.pk)]),
        )
        before = self.detail()
        response = self.send("patch", PROFILE_PATH, {"participation_status": "IN_TEAM"})
        self.assertEqual(response.status_code, 200, response.data)
        after = response.data["data"]
        self.assertEqual(after["participation_status"], "IN_TEAM")
        for field in set(before) - {"participation_status", "updated_at"}:
            self.assertEqual(after[field], before[field], field)

    def test_every_status_is_accepted(self):
        for status in Profile.ParticipationStatus.values:
            self.send("patch", PROFILE_PATH, {"participation_status": status})
            self.assertEqual(self.detail()["participation_status"], status)

    def test_bad_status_is_refused(self):
        for status in ("BUSY", "", None):
            response = self.send("patch", PROFILE_PATH, {"participation_status": status})
            self.assert_error(response, 400, "VALIDATION_ERROR", "participation_status")
        self.assertEqual(self.detail()["participation_status"], "SEEKING")

    def test_null_clears_affiliation(self):
        self.send("patch", PROFILE_PATH, {"class_no": None})
        data = self.detail()
        self.assertEqual((data["campus"], data["cohort"], data["class_no"]), ("DAEJEON", 16, None))

    def test_missing_profile_is_404(self):
        self.client = self.client_of(make_user("newcomer", with_profile=False))
        self.assert_error(self.send("patch", PROFILE_PATH, {"participation_status": "IN_TEAM"}), 404, "NOT_FOUND")


class TechnologyTest(ApiCase):
    def patch(self, *technology_ids):
        return self.send("patch", PROFILE_PATH, {"technology_ids": [str(pk) for pk in technology_ids]})

    def names(self):
        return [item["name"] for item in self.detail()["technologies"]]

    def test_list_is_replaced(self):
        self.patch(self.django.pk)
        self.patch(self.vue.pk)
        self.assertEqual(self.names(), ["테스트 Vue"])
        self.patch()
        self.assertEqual(self.names(), [])

    def test_repeated_ids_are_saved_once(self):
        self.assertEqual(self.patch(self.django.pk, self.django.pk).status_code, 200)
        self.assertEqual(self.names(), ["테스트 Django"])

    def test_unknown_technology_changes_nothing(self):
        self.patch(self.django.pk)
        self.assert_error(self.patch(self.vue.pk, uuid.uuid4()), 400, "VALIDATION_ERROR", "technology_ids")
        body = profile_body(introduction="바뀌면 안 됨", technology_ids=[str(uuid.uuid4())])
        self.assert_error(self.send("put", PROFILE_PATH, body), 400, "VALIDATION_ERROR", "technology_ids")
        self.assertEqual(self.names(), ["테스트 Django"])
        self.assertIsNone(self.detail()["introduction"])


class ProjectTest(ApiCase):
    def create(self, **changes):
        return self.send("post", PROJECTS_PATH, {**PROJECT, **changes})

    def path_of(self, response):
        return f"{PROJECTS_PATH}/{response.data['data']['id']}"

    def test_created_project_is_listed(self):
        response = self.create()
        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual({field: data[field] for field in PROJECT}, PROJECT)
        self.assertEqual(self.detail()["projects"], [data])

    def test_only_title_and_description_are_needed(self):
        response = self.send("post", PROJECTS_PATH, {"title": "제목", "description": ""})
        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual([data[field] for field in ("role", "url", "started_on", "ended_on")], [None] * 4)

    def test_put_clears_missing_fields(self):
        path = self.path_of(self.create())
        response = self.send("put", path, {"title": "새 제목", "description": "새 설명"})
        self.assertEqual(response.status_code, 200, response.data)
        data = response.data["data"]
        self.assertEqual((data["title"], data["description"]), ("새 제목", "새 설명"))
        self.assertEqual([data[field] for field in ("role", "url", "started_on", "ended_on")], [None] * 4)
        self.assertEqual(self.detail()["projects"], [data])

    def test_deleted_project_is_gone_but_kept_in_db(self):
        path = self.path_of(self.create())
        response = self.client.delete(path)
        self.assertEqual((response.status_code, response.data["data"]), (200, None))
        self.assertEqual(self.detail()["projects"], [])
        self.assertIsNotNone(ProfileProject.all_objects.get().deleted_at)
        self.assert_error(self.client.delete(path), 404, "NOT_FOUND")
        self.assert_error(self.send("put", path, PROJECT), 404, "NOT_FOUND")

    def test_project_of_another_user_is_404(self):
        path = self.path_of(self.create())
        self.client = self.client_of(make_user("other"))
        self.assert_error(self.send("put", path, {**PROJECT, "title": "남의 것"}), 404, "NOT_FOUND")
        self.assert_error(self.client.delete(path), 404, "NOT_FOUND")
        self.assertEqual(ProfileProject.objects.get().title, PROJECT["title"])

    def test_missing_profile_is_404(self):
        self.client = self.client_of(make_user("newcomer", with_profile=False))
        self.assert_error(self.create(), 404, "NOT_FOUND")

    def test_dates(self):
        self.assert_error(self.create(ended_on="2026-08-31"), 400, "VALIDATION_ERROR", "ended_on")
        self.assertEqual(self.create(ended_on="2026-09-01").status_code, 201)
        self.assertEqual(self.create(started_on=None).status_code, 201)

    def test_only_http_addresses_are_accepted(self):
        for url in ("javascript:alert(1)", "ftp://example.com/a", "github.com/example/books"):
            self.assert_error(self.create(url=url), 400, "VALIDATION_ERROR", "url")
        self.assertEqual(self.create(url="http://example.com").status_code, 201)
        self.assertIsNone(self.create(url="").data["data"]["url"])

    def test_limits(self):
        for field, length in (("title", 100), ("role", 50), ("description", PROJECT_DESCRIPTION_MAX_LENGTH)):
            self.assertEqual(self.create(**{field: "가" * length}).status_code, 201, field)
            self.assert_error(self.create(**{field: "가" * (length + 1)}), 400, "VALIDATION_ERROR", field)
        self.assert_error(self.create(title=" "), 400, "VALIDATION_ERROR", "title")


class UpdatedAtTest(ApiCase):
    def test_profile_writes(self):
        self.assert_touched(lambda: self.send("put", PROFILE_PATH, profile_body()))
        self.assert_touched(lambda: self.send("put", PROFILE_PATH, profile_body()))
        self.assert_touched(lambda: self.send("patch", PROFILE_PATH, {"participation_status": "IN_TEAM"}))
        self.assert_touched(lambda: self.send("patch", PROFILE_PATH, {"technology_ids": [str(self.vue.pk)]}))

    def test_project_writes(self):
        self.assert_touched(lambda: self.send("post", PROJECTS_PATH, PROJECT))
        path = f"{PROJECTS_PATH}/{ProfileProject.objects.get().pk}"
        self.assert_touched(lambda: self.send("put", path, PROJECT))
        self.assert_touched(lambda: self.client.delete(path))

    def test_roles_and_domains_come_from_the_list(self):
        domains = ["에듀테크", "그린테크", "이커머스", "모빌리티", "헬스케어"]
        response = self.send(
            "put", ONBOARDING_PATH, {"desired_roles": ["백엔드", "백엔드"], "interest_domains": domains}
        )
        self.assertEqual(response.status_code, 200, response.data)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.desired_roles, ["백엔드"])
        self.assertEqual(profile.interest_domains, domains)
        for body in (
            {"desired_roles": ["Backend"]},
            {"interest_domains": ["목록에 없음"]},
            {"interest_domains": ["교육"]},
            {"desired_roles": choices.roles()[: TAG_MAX_COUNT + 1]},
        ):
            self.assertEqual(self.send("put", ONBOARDING_PATH, body).status_code, 400, body)
        profile.refresh_from_db()
        self.assertEqual(profile.desired_roles, ["백엔드"])

    def test_technologies_after_onboarding(self):
        Profile.objects.filter(user=self.user).update(onboarded_at=timezone.now())
        self.assert_touched(lambda: self.send("put", ONBOARDING_PATH, {"technology_ids": [str(self.vue.pk)]}))

    def send_github(self):
        authorize_github(self.user)
        return self.send("put", ONBOARDING_PATH, {"github": "connect", "github_consent": True})

    @override_settings(GITHUB_TOKEN_ENCRYPTION_KEY=TOKEN_KEY)
    def test_github_after_onboarding(self):
        Profile.objects.filter(user=self.user).update(onboarded_at=timezone.now())
        self.assert_touched(self.send_github)
        self.assert_touched(self.send_github)

    @override_settings(GITHUB_TOKEN_ENCRYPTION_KEY=TOKEN_KEY)
    def test_refused_github_changes_nothing(self):
        GithubAccount.objects.create(
            user=make_user("other"), login="example-kim", github_user_id=1234, consented_at=timezone.now()
        )
        before = Profile.objects.get(user=self.user).updated_at
        self.assert_error(self.send_github(), 409, "GITHUB_ALREADY_LINKED")
        profile = Profile.objects.get(user=self.user)
        self.assertEqual((profile.updated_at, profile.onboarded_at), (before, None))

    def test_project_is_not_saved_without_the_profile(self):
        with mock.patch.object(Profile, "save", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                services.add_project(self.user.pk, PROJECT)
        self.assertFalse(ProfileProject.objects.exists())


class RaceTest(TransactionTestCase):
    def race(self, *jobs):
        gate = threading.Barrier(len(jobs))
        results = []

        def run(job):
            try:
                gate.wait()
                job()
                results.append("OK")
            except ApiError as error:
                results.append(error.error_code)
            except Exception as error:
                results.append(type(error).__name__)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return sorted(results)

    def test_same_technologies_saved_at_once(self):
        user = make_user()
        ids = [Technology.objects.create(name=f"테스트 기술 {number}").pk for number in range(3)]
        results = self.race(*[lambda: services.update_profile(user.pk, {"technology_ids": ids})] * 4)
        self.assertEqual(results, ["OK"] * 4)
        self.assertEqual(ProfileTechnology.objects.filter(profile__user=user).count(), 3)

    def test_profile_created_at_once(self):
        user = make_user(with_profile=False)
        ids = [Technology.objects.create(name="테스트 기술").pk]
        results = self.race(*[lambda: services.save_profile(user, profile_body(technology_ids=ids))] * 4)
        self.assertEqual(results, ["OK"] * 4)
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)
        self.assertEqual(ProfileTechnology.objects.filter(profile__user=user).count(), 1)

    def test_project_deleted_at_once_is_deleted_once(self):
        user = make_user()
        project = services.add_project(user.pk, PROJECT)
        results = self.race(*[lambda: services.remove_project(user.pk, project.pk)] * 4)
        self.assertEqual(results, ["NOT_FOUND"] * 3 + ["OK"])

    def test_deleted_project_is_not_revived_by_put(self):
        user = make_user()
        project = services.add_project(user.pk, PROJECT)
        self.race(
            lambda: services.remove_project(user.pk, project.pk),
            lambda: services.replace_project(user.pk, project.pk, PROJECT),
        )
        self.assertFalse(ProfileProject.objects.filter(pk=project.pk).exists())
