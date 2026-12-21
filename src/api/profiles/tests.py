from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from accounts.models import User
from profiles import seed_data
from profiles.models import Profile, ProfileProject, ProfileTechnology
from recruitment.models import RecruitmentPost
from technologies.models import Technology, TechnologyAlias


def run(*args):
    out = StringIO()
    call_command(*args, stdout=out)
    return out.getvalue()


@override_settings(DEBUG=True)
class SeedTestDataTest(TestCase):
    def test_fill_creates_students_and_posts_that_cannot_log_in(self):
        run("seed_test_data")
        self.assertEqual(Profile.objects.count(), len(seed_data.STUDENTS))
        self.assertEqual(RecruitmentPost.objects.count(), len(seed_data.POSTS))
        user = User.objects.get(nickname="seed_kim_api")
        self.assertFalse(user.has_usable_password())
        self.assertGreater(ProfileTechnology.objects.filter(profile__user=user).count(), 0)

    def test_posts_without_contest_are_project(self):
        run("seed_test_data")
        kinds = set(RecruitmentPost.objects.values_list("kind", flat=True))
        self.assertEqual(kinds, {RecruitmentPost.Kind.PROJECT})

    def test_fill_twice_does_not_duplicate(self):
        run("seed_test_data")
        run("seed_test_data")
        self.assertEqual(User.objects.count(), len(seed_data.STUDENTS))
        self.assertEqual(RecruitmentPost.objects.count(), len(seed_data.POSTS))
        self.assertEqual(ProfileProject.objects.count(), len(seed_data.STUDENTS))

    def test_bulk_replaces_previous_bulk_data_only(self):
        run("seed_test_data")
        run("seed_test_data", "--bulk", "30")
        run("seed_test_data", "--bulk", "10")
        self.assertEqual(User.objects.filter(nickname__startswith="seed_bulk_").count(), 10)
        self.assertEqual(User.objects.count(), len(seed_data.STUDENTS) + 10)
        self.assertEqual(RecruitmentPost.objects.count(), len(seed_data.POSTS) + 10)
        user = User.objects.get(nickname="seed_bulk_0001")
        self.assertFalse(user.has_usable_password())
        self.assertGreater(ProfileTechnology.objects.filter(profile__user=user).count(), 0)

    def test_clear_removes_bulk_data(self):
        run("seed_test_data", "--bulk", "10")
        run("seed_test_data", "--clear")
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(RecruitmentPost.objects.count(), 0)

    def test_bulk_rejects_zero(self):
        with self.assertRaises(CommandError):
            run("seed_test_data", "--bulk", "0")

    def test_clear_removes_only_seed_data(self):
        real = User.objects.create(
            login_id="real_user",
            nickname="real",
            mattermost_username="real",
            mattermost_verified_at="2026-12-01T00:00:00Z",
            privacy_consented_at="2026-12-01T00:00:00Z",
        )
        run("seed_test_data")
        run("seed_test_data", "--clear")
        self.assertEqual(list(User.objects.values_list("nickname", flat=True)), ["real"])
        self.assertEqual(Profile.objects.count(), 0)
        self.assertEqual(RecruitmentPost.objects.count(), 0)
        self.assertTrue(User.objects.filter(pk=real.pk).exists())

    def test_clear_removes_recommendations_that_point_to_seed_data(self):
        from recommendations.models import RecommendationItem, RecommendationRequest

        real = User.objects.create(
            login_id="real_user",
            nickname="real",
            mattermost_username="real",
            mattermost_verified_at="2026-12-01T00:00:00Z",
            privacy_consented_at="2026-12-01T00:00:00Z",
        )
        run("seed_test_data")
        post = RecruitmentPost.objects.first()
        request = RecommendationRequest.objects.create(requester=real, kind="TEAM", post=post, conditions={}, model_name="m", status="SUCCEEDED")
        RecommendationItem.objects.create(request=request, rank=1, score=0.5, reason="r", evidence=[], target_post=post)
        run("seed_test_data", "--clear")
        self.assertEqual(RecommendationItem.objects.count(), 0)
        self.assertEqual(RecommendationRequest.objects.count(), 0)

    def test_requires_technologies_first(self):
        TechnologyAlias.objects.all().delete()
        Technology.objects.all().delete()
        with self.assertRaises(CommandError):
            run("seed_test_data")


class SeedGuardTest(TestCase):
    @override_settings(DEBUG=False)
    def test_refuses_outside_development(self):
        with self.assertRaises(CommandError):
            run("seed_test_data")
        self.assertEqual(User.objects.count(), 0)
