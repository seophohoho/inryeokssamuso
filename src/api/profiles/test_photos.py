import base64
import io
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import NotAuthenticated
from rest_framework.test import APIClient, APITestCase

from accounts import services as account_services
from accounts.models import MattermostVerification, User
from accounts.tokens import hash_verification_code, hash_verification_token
from github_data import services as github_services
from github_data.models import GithubAccount
from profiles import photos, services
from profiles.models import Profile

ACCOUNTS_PATH = "/api/v1/auth/accounts"
ME_PATH = "/api/v1/me"
PROFILE_PATH = "/api/v1/me/profile"
STUDENTS_PATH = "/api/v1/students"
TOKEN = "test-verification-token-1234567890"
PASSWORD = "correct-horse-battery"
GPS_IFD = 0x8825
ORIENTATION = 0x0112


def picture(kind="PNG", size=(256, 256), color=(200, 30, 30), **options):
    output = io.BytesIO()
    Image.new("RGB", size, color).save(output, kind, **options)
    return base64.b64encode(output.getvalue()).decode()


def opened(content):
    image = Image.open(io.BytesIO(content))
    image.load()
    return image


class ToWebpTest(SimpleTestCase):
    def test_every_allowed_format_becomes_a_square_webp(self):
        for kind in photos.FORMATS:
            with self.subTest(kind=kind):
                image = opened(photos.to_webp(picture(kind, size=(400, 300))))
                self.assertEqual((image.format, image.size), ("WEBP", (photos.SIDE, photos.SIDE)))

    def test_location_and_other_metadata_are_dropped(self):
        exif = Image.Exif()
        exif[0x010F] = "SecretCamera"
        exif.get_ifd(GPS_IFD)[1] = "N"
        encoded = picture("JPEG", exif=exif, icc_profile=b"SecretProfile", comment=b"SecretComment")
        self.assertIn(b"SecretCamera", base64.b64decode(encoded))
        content = photos.to_webp(encoded)
        self.assertNotIn(b"Secret", content)
        self.assertEqual(dict(opened(content).getexif()), {})

    def test_rotated_photo_is_set_upright(self):
        source = Image.new("RGB", (256, 256), (255, 0, 0))
        source.paste((0, 0, 255), (0, 0, 256, 128))
        exif = Image.Exif()
        exif[ORIENTATION] = 3
        output = io.BytesIO()
        source.save(output, "JPEG", exif=exif)
        image = opened(photos.to_webp(base64.b64encode(output.getvalue()).decode())).convert("RGB")
        self.assertGreater(image.getpixel((128, 20))[0], 200)
        self.assertGreater(image.getpixel((128, 236))[2], 200)

    def test_transparency_is_kept(self):
        output = io.BytesIO()
        Image.new("RGBA", (256, 256), (0, 0, 0, 0)).save(output, "PNG")
        image = opened(photos.to_webp(base64.b64encode(output.getvalue()).decode()))
        self.assertEqual(image.convert("RGBA").getpixel((128, 128))[3], 0)

    def test_anything_else_is_refused(self):
        svg = base64.b64encode(b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>").decode()
        broken = {
            "empty": "",
            "not text": 123,
            "not base64": "사진",
            "svg": svg,
            "gif": picture("GIF"),
            "cut off": base64.b64encode(base64.b64decode(picture("JPEG"))[:200]).decode(),
            "too many pixels": picture(size=(photos.MAX_UPLOAD_SIDE + 1, 1)),
            "too long": "A" * (photos.MAX_ENCODED_LENGTH + 1),
        }
        for name, value in broken.items():
            with self.subTest(name), self.assertRaises(photos.InvalidPhoto):
                photos.to_webp(value)


class PhotoCase(APITestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        settings = override_settings(PROFILE_PHOTO_DIR=self.folder)
        settings.enable()
        self.addCleanup(settings.disable)

    def files(self):
        return sorted(path.name for path in self.folder.iterdir())

    def assert_field_error(self, response, field):
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn(field, response.data["error"]["fields"])


class SignupPhotoTest(PhotoCase):
    def setUp(self):
        super().setUp()
        now = timezone.now()
        MattermostVerification.objects.create(
            mattermost_user_id="mmuser1234567890abcdef1234",
            mattermost_username="kim",
            code_hash=hash_verification_code("123456"),
            session_token_hash=hash_verification_token(TOKEN),
            purpose=MattermostVerification.Purpose.SIGNUP,
            expires_at=now + timedelta(minutes=5),
            verified_at=now,
        )

    def sign_up(self, **changes):
        body = {"verification_token": TOKEN, "login_id": "apikim", "password": PASSWORD, "privacy_consent": True, **changes}
        return self.client.post(ACCOUNTS_PATH, body, format="json")

    def test_photo_is_saved_with_the_account(self):
        response = self.sign_up(photo=picture())
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.files(), [f"{Profile.objects.get().photo_key}.webp"])

    def test_photo_is_optional(self):
        response = self.sign_up()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNone(Profile.objects.get().photo_key)
        self.assertEqual(self.files(), [])

    def test_photo_can_be_null(self):
        response = self.sign_up(photo=None)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNone(Profile.objects.get().photo_key)

    def test_broken_photo_leaves_the_code_usable(self):
        self.assert_field_error(self.sign_up(photo="broken"), "photo")
        self.assertFalse(User.objects.exists())
        self.assertEqual(self.sign_up(photo=picture()).status_code, 201)

    def test_failed_signup_leaves_no_file(self):
        now = timezone.now()
        User.objects.create(
            login_id="apikim", nickname="lee", mattermost_username="lee", mattermost_verified_at=now, privacy_consented_at=now
        )
        response = self.sign_up(photo=picture())
        self.assertEqual(response.data["error"]["code"], "LOGIN_ID_TAKEN")
        self.assertEqual(self.files(), [])


class ProfilePhotoTest(PhotoCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user("student")
        self.viewer = self.client_of(self.make_user("viewer"))
        self.client = self.client_of(self.user)

    def make_user(self, name):
        now = timezone.now()
        user = User(login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now)
        user.set_password(PASSWORD)
        user.save()
        Profile.objects.create(user=user, participation_status="SEEKING")
        return user

    def client_of(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def save(self, **changes):
        body = {
            "introduction": None,
            "participation_status": "SEEKING",
            "desired_roles": [],
            "interest_domains": [],
            "technology_ids": [],
            **changes,
        }
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.put(PROFILE_PATH, body, format="json")

    def photo_url(self):
        return self.client.get(PROFILE_PATH).data["data"]["photo_url"]

    def test_photo_is_shown_in_profile_card_and_detail(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        self.assertTrue(url.startswith(photos.URL_PREFIX))
        card = self.viewer.get(STUDENTS_PATH).data["data"]["items"][0]
        detail = self.viewer.get(f"{STUDENTS_PATH}/{self.user.pk}").data["data"]
        self.assertEqual([self.photo_url(), card["photo_url"], detail["photo_url"]], [url] * 3)

    def test_new_photo_replaces_the_old_file_and_address(self):
        old = self.save(photo=picture()).data["data"]["photo_url"]
        new = self.save(photo=picture(color=(0, 0, 200))).data["data"]["photo_url"]
        self.assertNotEqual(old, new)
        self.assertEqual(self.files(), [new.removeprefix(photos.URL_PREFIX) + ".webp"])
        self.assertEqual(self.viewer.get(old).status_code, 404)

    def test_saving_without_the_field_keeps_the_photo(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        self.save(introduction="소개만 고침")
        self.assertEqual(self.photo_url(), url)
        self.assertEqual(len(self.files()), 1)

    def test_null_removes_the_photo(self):
        self.save(photo=picture())
        self.assertIsNone(self.save(photo=None).data["data"]["photo_url"])
        self.assertEqual(self.files(), [])

    def test_failed_save_keeps_the_old_photo_only(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        kept = self.files()
        failed = self.save(photo=picture(color=(0, 0, 200)), github="connect", github_consent=True)
        self.assertGreaterEqual(failed.status_code, 400)
        self.assertEqual((self.photo_url(), self.files()), (url, kept))
        self.assert_field_error(self.save(photo="broken"), "photo")
        self.assertEqual((self.photo_url(), self.files()), (url, kept))

    def test_photo_needs_login_and_is_handed_to_nginx(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        self.assertEqual(APIClient().get(url).status_code, 401)
        response = self.viewer.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertEqual(response["X-Accel-Redirect"], f"{photos.INTERNAL_PREFIX}{self.files()[0]}")
        self.assertTrue(response["Cache-Control"].startswith("private"))

    def withdraw(self):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(ME_PATH, {"password": PASSWORD}, format="json")

    def test_withdrawal_deletes_the_photo_right_away(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        self.assertEqual(self.withdraw().status_code, 200)
        self.assertEqual(self.files(), [])
        self.assertIsNone(Profile.objects.get(user_id=self.user.pk).photo_key)
        self.assertEqual(self.viewer.get(url).status_code, 404)

    def test_failed_withdrawal_keeps_the_photo(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        with mock.patch.object(github_services, "unlink", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.withdraw()
        self.assertEqual(self.photo_url(), url)
        self.assertEqual(len(self.files()), 1)

    def test_undeletable_file_does_not_break_withdrawal(self):
        url = self.save(photo=picture()).data["data"]["photo_url"]
        with mock.patch.object(Path, "unlink", side_effect=PermissionError), self.assertLogs(photos.logger, "ERROR"):
            self.assertEqual(self.withdraw().status_code, 200)
        self.assertEqual(self.viewer.get(url).status_code, 404)


class WithdrawalRaceTest(TransactionTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        override = override_settings(PROFILE_PHOTO_DIR=self.folder)
        override.enable()
        self.addCleanup(override.disable)
        now = timezone.now()
        self.user = User(
            login_id="leaver",
            nickname="leaver",
            mattermost_username="leaver",
            mattermost_verified_at=now,
            privacy_consented_at=now,
        )
        self.user.set_password(PASSWORD)
        self.user.save()
        Profile.objects.create(user=self.user, participation_status="SEEKING")

    def wait_for_blocked_query(self):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT EXISTS (SELECT 1 FROM pg_locks "
                    "WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))"
                )
                if cursor.fetchone()[0]:
                    return
            time.sleep(0.02)
        raise AssertionError("겹치지 않았습니다.")

    def overlap(self, first, second, pause_at):
        original = getattr(github_services, pause_at)
        paused = threading.Event()
        errors = {}

        def pause(*args):
            if threading.current_thread().name == "first" and not paused.is_set():
                paused.set()
                self.wait_for_blocked_query()
            return original(*args)

        def run(name, job):
            try:
                if name == "second":
                    paused.wait(5)
                job(User.objects.get(pk=self.user.pk) if name == "first" else stale)
            except BaseException as error:
                errors[name] = type(error)
            finally:
                connection.close()

        stale = User.objects.get(pk=self.user.pk)
        with mock.patch.object(github_services, pause_at, pause):
            threads = [
                threading.Thread(name=name, target=run, args=(name, job))
                for name, job in (("first", first), ("second", second))
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        return errors

    def test_save_that_waited_for_withdrawal_leaves_no_photo(self):
        content = photos.to_webp(picture())
        body = {
            "participation_status": "SEEKING",
            "desired_roles": [],
            "interest_domains": [],
            "technology_ids": [],
            "photo": content,
        }
        errors = self.overlap(
            lambda user: account_services.withdraw(user, PASSWORD),
            lambda user: services.save_profile(user, body),
            "unlink",
        )
        self.assertEqual(errors, {"second": NotAuthenticated})
        self.assertIsNone(Profile.objects.get(user_id=self.user.pk).photo_key)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_withdrawal_and_github_disconnect_do_not_deadlock(self):
        GithubAccount.objects.create(user=self.user, login="leaver", github_user_id=1, consented_at=timezone.now())
        errors = self.overlap(
            github_services.disconnect,
            lambda user: account_services.withdraw(user, PASSWORD),
            "_revoke_after_commit",
        )
        self.assertEqual(errors, {})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
