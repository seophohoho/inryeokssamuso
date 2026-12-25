from datetime import timedelta
from urllib.parse import urlencode

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts import services
from accounts.models import NICKNAME_CHANGE_LIMIT, MattermostVerification, RefreshToken, User
from accounts.tokens import hash_refresh_token, hash_verification_code, hash_verification_token
from common.exceptions import ApiError
from profiles.models import Profile
from recruitment.models import RecruitmentPost

USERNAME = "kim"
MM_USER_ID = "mmuser1234567890abcdef1234"
CODE = "123456"
TOKEN = "test-verification-token-1234567890"
SLASH_TOKEN = "slash-secret-token-value"
OTHER_SLASH_TOKEN = "other-team-token-value"


class RejoinTest(TestCase):
    def setUp(self):
        now = timezone.now()
        self.user = User.objects.create(
            login_id=USERNAME,
            nickname=USERNAME,
            mattermost_username=USERNAME,
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        self.post = RecruitmentPost.objects.create(
            author=self.user, kind="OTHER", title="프론트 구합니다", description="설명", roles=[], status="OPEN"
        )
        self.user.delete()
        RecruitmentPost.objects.filter(pk=self.post.pk).update(updated_at=now - timedelta(days=1))
        MattermostVerification.objects.create(
            mattermost_user_id=MM_USER_ID,
            mattermost_username=USERNAME,
            code_hash=hash_verification_code(CODE),
            session_token_hash=hash_verification_token(TOKEN),
            purpose=MattermostVerification.Purpose.SIGNUP,
            expires_at=now + timedelta(minutes=5),
            verified_at=now,
        )

    def test_rejoining_refreshes_own_posts(self):
        before = timezone.now()
        user, _ = services.sign_up(
            verification_token=TOKEN, login_id=USERNAME, password="new-password-1", affiliation={}
        )
        self.assertEqual(user.pk, self.user.pk)
        self.assertEqual(user.mattermost_user_id, MM_USER_ID)
        self.post.refresh_from_db()
        self.assertGreaterEqual(self.post.updated_at, before)

    def test_rejoining_keeps_the_used_nickname_changes(self):
        User.all_objects.filter(pk=self.user.pk).update(nickname_change_count=NICKNAME_CHANGE_LIMIT)
        user, _ = services.sign_up(
            verification_token=TOKEN, login_id=USERNAME, password="new-password-1", affiliation={}
        )
        user.refresh_from_db()
        self.assertEqual((user.nickname, user.nickname_change_count), (None, NICKNAME_CHANGE_LIMIT))
        services.use_nickname_change(user.pk, "새 이름")
        user.refresh_from_db()
        self.assertEqual((user.nickname, user.nickname_change_count), ("새 이름", NICKNAME_CHANGE_LIMIT))
        with self.assertRaises(ApiError) as caught:
            services.use_nickname_change(user.pk, "또 다른 이름")
        self.assertEqual(caught.exception.error_code, "NICKNAME_CHANGES_USED_UP")


class SignUpNicknameTest(TestCase):
    def sign_up(self, name):
        token = f"{name}-verification-token"
        now = timezone.now()
        MattermostVerification.objects.create(
            mattermost_user_id=f"id-{name}",
            mattermost_username=name,
            code_hash=hash_verification_code(name),
            session_token_hash=hash_verification_token(token),
            purpose=MattermostVerification.Purpose.SIGNUP,
            expires_at=now + timedelta(minutes=5),
            verified_at=now,
        )
        user, _ = services.sign_up(verification_token=token, login_id=name, password="new-password-1", affiliation={})
        user.refresh_from_db()
        return user

    def test_new_users_have_no_nickname_yet(self):
        self.assertEqual([self.sign_up(name).nickname for name in ("kim", "park")], [None, None])

    def test_someone_using_my_mattermost_name_does_not_block_my_signup(self):
        early = self.sign_up("early")
        services.use_nickname_change(early.pk, "kim")
        self.assertIsNone(self.sign_up("kim").nickname)


class NicknameChangeTest(APITestCase):
    path = "/api/v1/me/nickname"

    def setUp(self):
        self.user = self.make_user("kim")
        self.client.force_authenticate(self.user)

    def make_user(self, name):
        now = timezone.now()
        return User.objects.create(
            login_id=name,
            nickname=name,
            mattermost_username=name,
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )

    def put(self, nickname):
        return self.client.put(self.path, {"nickname": nickname}, format="json")

    def assert_refused(self, response, status, code):
        self.assertEqual((response.status_code, response.data["error"]["code"]), (status, code))

    def assert_user(self, nickname, count):
        self.user.refresh_from_db()
        self.assertEqual((self.user.nickname, self.user.nickname_change_count), (nickname, count))

    def test_changes_twice_and_refuses_the_third(self):
        self.assertEqual(self.put("하나").data["data"], {"nickname": "하나", "nickname_changes_left": 1})
        self.assertEqual(self.put("둘").data["data"], {"nickname": "둘", "nickname_changes_left": 0})
        self.assert_refused(self.put("셋"), 409, "NICKNAME_CHANGES_USED_UP")
        self.assert_user("둘", 2)

    def test_taken_nickname_does_not_use_a_change(self):
        self.make_user("park")
        self.assert_refused(self.put("park"), 409, "NICKNAME_TAKEN")
        self.assert_user("kim", 0)

    def test_sending_the_same_nickname_again_does_not_use_a_change(self):
        self.put("하나")
        self.assertEqual(self.put("하나").data["data"], {"nickname": "하나", "nickname_changes_left": 1})
        self.put("둘")
        self.assertEqual(self.put("둘").data["data"], {"nickname": "둘", "nickname_changes_left": 0})

    def test_dropped_nickname_is_free_for_others(self):
        self.put("하나")
        self.put("둘")
        self.client.force_authenticate(self.make_user("park"))
        self.assertEqual(self.put("하나").status_code, 200)

    def test_mattermost_name_of_others_is_refused_even_when_not_in_use(self):
        self.put("하나")
        other = self.make_user("park")
        self.client.force_authenticate(other)
        self.assert_refused(self.put("kim"), 409, "NICKNAME_TAKEN")
        self.user.delete()
        self.assert_refused(self.put("kim"), 409, "NICKNAME_TAKEN")
        other.refresh_from_db()
        self.assertEqual((other.nickname, other.nickname_change_count), ("park", 0))

    def test_mattermost_name_of_others_is_refused_in_any_letter_case(self):
        self.put("하나")
        self.client.force_authenticate(self.make_user("park"))
        for name in ("Kim", "KIM", "kIm"):
            self.assert_refused(self.put(name), 409, "NICKNAME_TAKEN")

    def test_own_mattermost_name_can_be_used_in_any_letter_case(self):
        self.assertEqual(self.put("Kim").data["data"], {"nickname": "Kim", "nickname_changes_left": 1})

    def test_nicknames_that_differ_only_in_letter_case_are_different(self):
        self.put("Hana")
        self.client.force_authenticate(self.make_user("park"))
        self.assertEqual(self.put("hana").status_code, 200)

    def test_own_mattermost_name_can_be_taken_back(self):
        self.put("하나")
        self.assertEqual(self.put("kim").data["data"], {"nickname": "kim", "nickname_changes_left": 0})

    def test_naming_for_the_first_time_does_not_use_a_change(self):
        User.objects.filter(pk=self.user.pk).update(nickname=None)
        self.assertEqual(self.put("하나").data["data"], {"nickname": "하나", "nickname_changes_left": 2})
        self.assert_user("하나", 0)

    def test_change_refreshes_search(self):
        long_ago = timezone.now() - timedelta(days=1)
        profile = Profile.objects.create(user=self.user, participation_status="SEEKING")
        post = RecruitmentPost.objects.create(
            author=self.user, kind="OTHER", title="구합니다", description="설명", roles=[], status="OPEN"
        )
        Profile.objects.filter(pk=profile.pk).update(updated_at=long_ago)
        RecruitmentPost.objects.filter(pk=post.pk).update(updated_at=long_ago)
        self.put("하나")
        profile.refresh_from_db()
        post.refresh_from_db()
        self.assertGreater(profile.updated_at, long_ago)
        self.assertGreater(post.updated_at, long_ago)

    def test_me_tells_how_many_changes_are_left(self):
        me = self.client.get("/api/v1/me").data["data"]
        self.assertEqual((me["nickname_changes_left"], me["nickname_change_limit"]), (2, 2))
        self.put("하나")
        self.client.force_authenticate(User.objects.get(pk=self.user.pk))
        self.assertEqual(self.client.get("/api/v1/me").data["data"]["nickname_changes_left"], 1)

    def test_blank_long_and_missing_nicknames_are_refused(self):
        for nickname in ("   ", "가" * 31, None):
            self.assert_refused(self.put(nickname), 400, "VALIDATION_ERROR")
        self.assert_user("kim", 0)

    def test_login_is_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.put("하나").status_code, 401)


class NicknameAvailabilityTest(APITestCase):
    path = "/api/v1/me/nickname-availability"

    def setUp(self):
        now = timezone.now()
        self.user, self.other = [
            User.objects.create(
                login_id=name,
                nickname=name,
                mattermost_username=name,
                mattermost_verified_at=now,
                privacy_consented_at=now,
            )
            for name in (USERNAME, "lee")
        ]

    def ask(self, nickname):
        self.client.force_authenticate(user=self.user)
        return self.client.get(self.path, {"nickname": nickname})

    def test_new_and_own_names_are_available(self):
        self.assertTrue(self.ask("park").data["data"]["available"])
        self.assertTrue(self.ask(USERNAME).data["data"]["available"])

    def test_names_of_others_are_taken_even_after_withdrawal(self):
        self.assertFalse(self.ask("lee").data["data"]["available"])
        self.other.delete()
        self.assertFalse(self.ask("lee").data["data"]["available"])

    def test_mattermost_names_of_others_are_taken_even_when_not_in_use(self):
        User.objects.filter(pk=self.other.pk).update(nickname="이")
        self.assertFalse(self.ask("lee").data["data"]["available"])
        self.assertFalse(self.ask("Lee").data["data"]["available"])

    def test_bad_names_are_refused(self):
        self.assertEqual(self.ask(" ").status_code, 400)
        self.assertEqual(self.ask("a" * 31).status_code, 400)

    def test_login_is_needed(self):
        self.assertEqual(self.client.get(self.path, {"nickname": "park"}).status_code, 401)


@override_settings(MATTERMOST_SLASH_TOKENS=[SLASH_TOKEN, OTHER_SLASH_TOKEN], MATTERMOST_SLASH_COMMAND="/inryeokssamuso")
class SlashAuthFlowTest(APITestCase):
    def post_json(self, path, data=None):
        return self.client.post(path, data or {}, format="json")

    def post_slash(self, data):
        return self.client.post(
            "/api/v1/auth/mattermost/slash",
            urlencode(data),
            content_type="application/x-www-form-urlencoded",
        )

    @override_settings(MATTERMOST_SLASH_TOKENS=[])
    def test_unconfigured_slash_token_returns_503(self):
        res = self.post_json("/api/v1/auth/signup-codes")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.data["error"]["code"], "MATTERMOST_UNAVAILABLE")

        slash = self.post_slash({"token": "any", "user_id": MM_USER_ID, "user_name": USERNAME, "text": "123456"})
        self.assertEqual(slash.status_code, 503)

    def test_slash_rejects_wrong_token(self):
        for token in ("wrong", "", "가나다", f"{SLASH_TOKEN},{OTHER_SLASH_TOKEN}"):
            with self.subTest(token=token):
                res = self.post_slash({"token": token, "user_id": MM_USER_ID, "user_name": USERNAME, "text": "123456"})
                self.assertEqual(res.status_code, 403)

    def test_slash_rejects_token_that_is_not_text(self):
        for token in (123, True, [SLASH_TOKEN], None):
            with self.subTest(token=token):
                res = self.post_json(
                    "/api/v1/auth/mattermost/slash",
                    {"token": token, "user_id": MM_USER_ID, "user_name": USERNAME, "text": "123456"},
                )
                self.assertEqual(res.status_code, 403)

    def test_slash_accepts_every_registered_token(self):
        for index, token in enumerate((SLASH_TOKEN, OTHER_SLASH_TOKEN)):
            with self.subTest(token=token):
                issued = self.post_json("/api/v1/auth/signup-codes").data["data"]
                res = self.post_slash(
                    {"token": token, "user_id": f"mmid{index}", "user_name": f"user{index}", "text": issued["code"]}
                )
                self.assertEqual(res.status_code, 200)
                status = self.post_json(
                    "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
                )
                self.assertEqual(status.data["data"]["status"], "VERIFIED")

    def test_signup_reverse_flow_end_to_end(self):
        issued_res = self.post_json("/api/v1/auth/signup-codes")
        self.assertEqual(issued_res.status_code, 201)
        issued = issued_res.data["data"]
        self.assertEqual(issued["command"], "/inryeokssamuso")
        self.assertRegex(issued["code"], r"^\d{6}$")

        status_res = self.post_json(
            "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data["data"]["status"], "PENDING")
        self.assertIsNone(status_res.data["data"]["mattermost_username"])

        early = self.post_json(
            "/api/v1/auth/accounts",
            {
                "verification_token": issued["verification_token"],
                "login_id": "apikim",
                "password": "correct-horse-battery",
                "privacy_consent": True,
            },
        )
        self.assertEqual(early.status_code, 400)
        self.assertEqual(early.data["error"]["code"], "VERIFICATION_PENDING")

        bad_text = self.post_slash(
            {"token": SLASH_TOKEN, "user_id": MM_USER_ID, "user_name": "Kim_Backend", "text": "help"}
        )
        self.assertEqual(bad_text.status_code, 200)
        self.assertEqual(bad_text.data["response_type"], "ephemeral")
        self.assertIn("사용법", bad_text.data["text"])

        slash_res = self.post_slash(
            {
                "token": SLASH_TOKEN,
                "user_id": MM_USER_ID,
                "user_name": "Kim_Backend",
                "text": f"인증 {issued['code']}",
            }
        )
        self.assertEqual(slash_res.status_code, 200)
        self.assertEqual(slash_res.data["response_type"], "ephemeral")
        self.assertIn("@kim_backend", slash_res.data["text"])

        verified_res = self.post_json(
            "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
        )
        self.assertEqual(verified_res.status_code, 200)
        self.assertEqual(verified_res.data["data"]["status"], "VERIFIED")
        self.assertEqual(verified_res.data["data"]["mattermost_username"], "kim_backend")

        wrong_purpose = self.post_json(
            "/api/v1/auth/password-resets",
            {"verification_token": issued["verification_token"], "new_password": "new-password-123"},
        )
        self.assertEqual(wrong_purpose.status_code, 400)
        self.assertEqual(wrong_purpose.data["error"]["code"], "INVALID_VERIFICATION")

        create_res = self.post_json(
            "/api/v1/auth/accounts",
            {
                "verification_token": issued["verification_token"],
                "login_id": "apikim",
                "password": "correct-horse-battery",
                "privacy_consent": True,
            },
        )
        self.assertEqual(create_res.status_code, 201)
        user = User.objects.get(login_id="apikim")
        self.assertEqual(user.mattermost_username, "kim_backend")
        self.assertEqual(user.mattermost_user_id, MM_USER_ID)

        consumed_status = self.post_json(
            "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
        )
        self.assertEqual(consumed_status.data["data"]["status"], "CONSUMED")

        reused = self.post_json(
            "/api/v1/auth/accounts",
            {
                "verification_token": issued["verification_token"],
                "login_id": "apikim2",
                "password": "correct-horse-battery",
                "privacy_consent": True,
            },
        )
        self.assertEqual(reused.status_code, 400)

    def test_already_registered_user_cannot_verify_signup_code(self):
        now = timezone.now()
        User.objects.create(
            login_id="apikim",
            nickname="apikim",
            mattermost_user_id=MM_USER_ID,
            mattermost_username="kim_backend",
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        issued = self.post_json("/api/v1/auth/signup-codes").data["data"]
        slash_res = self.post_slash(
            {"token": SLASH_TOKEN, "user_id": MM_USER_ID, "user_name": "kim_backend", "text": issued["code"]}
        )
        self.assertEqual(slash_res.status_code, 200)
        self.assertIn("이미 가입된", slash_res.data["text"])

        status_res = self.post_json(
            "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
        )
        self.assertEqual(status_res.data["data"]["status"], "PENDING")

    def test_password_reset_reverse_flow_and_backfill(self):
        now = timezone.now()
        user = User.objects.create(
            login_id="apikim",
            nickname="apikim",
            mattermost_username="kim_backend",
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        user.set_password("old-password-1")
        user.save(update_fields=["password"])
        RefreshToken.objects.create(
            user=user,
            token_hash=hash_refresh_token("existing-refresh-token"),
            expires_at=now + timedelta(days=7),
        )

        issued = self.post_json("/api/v1/auth/password-reset-codes").data["data"]

        stranger = self.post_slash(
            {"token": SLASH_TOKEN, "user_id": "other_mm_id", "user_name": "stranger", "text": issued["code"]}
        )
        self.assertEqual(stranger.status_code, 200)
        self.assertIn("가입된 계정이 없는", stranger.data["text"])

        slash_res = self.post_slash(
            {
                "token": SLASH_TOKEN,
                "user_id": MM_USER_ID,
                "user_name": "kim_backend",
                "text": f"{issued['code'][:3]}-{issued['code'][3:]}",
            }
        )
        self.assertEqual(slash_res.status_code, 200)
        self.assertIn("비밀번호 재설정 인증이 완료", slash_res.data["text"])

        reset_res = self.post_json(
            "/api/v1/auth/password-resets",
            {"verification_token": issued["verification_token"], "new_password": "new-password-2"},
        )
        self.assertEqual(reset_res.status_code, 200)

        user.refresh_from_db()
        self.assertTrue(user.check_password("new-password-2"))
        self.assertEqual(user.mattermost_user_id, MM_USER_ID)
        self.assertFalse(RefreshToken.objects.filter(user=user, revoked_at__isnull=True).exists())

    def test_expired_code_is_rejected(self):
        issued = self.post_json("/api/v1/auth/signup-codes").data["data"]
        MattermostVerification.objects.filter(
            session_token_hash=hash_verification_token(issued["verification_token"])
        ).update(expires_at=timezone.now() - timedelta(seconds=1))

        slash_res = self.post_slash(
            {"token": SLASH_TOKEN, "user_id": MM_USER_ID, "user_name": "kim_backend", "text": issued["code"]}
        )
        self.assertIn("만료", slash_res.data["text"])

        status_res = self.post_json(
            "/api/v1/auth/verification-status", {"verification_token": issued["verification_token"]}
        )
        self.assertEqual(status_res.data["data"]["status"], "EXPIRED")
