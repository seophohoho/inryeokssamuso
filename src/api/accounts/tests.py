from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts import services
from accounts.models import MattermostVerification, User
from accounts.tokens import hash_verification_code
from recruitment.models import RecruitmentPost

USERNAME = "kim"
CODE = "123456"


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
            mattermost_username=USERNAME,
            code_hash=hash_verification_code(MattermostVerification.Purpose.SIGNUP, USERNAME, CODE),
            purpose=MattermostVerification.Purpose.SIGNUP,
            expires_at=now + timedelta(minutes=5),
        )

    def test_rejoining_refreshes_own_posts(self):
        before = timezone.now()
        user, _ = services.sign_up(
            username=USERNAME, code=CODE, login_id=USERNAME, password="new-password-1", affiliation={}
        )
        self.assertEqual(user.pk, self.user.pk)
        self.post.refresh_from_db()
        self.assertGreaterEqual(self.post.updated_at, before)
