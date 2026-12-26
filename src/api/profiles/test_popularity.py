import threading
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from common.exceptions import ApiError
from profiles import selectors, services
from profiles.models import PopularityVote
from profiles.test_my_profile import make_user

PATH = "/internal/v1/popularity-votes"


class PopularityCase(APITestCase):
    def setUp(self):
        self.voter = make_user("voter")
        self.target = make_user("target")
        self.client.credentials(HTTP_X_INTERNAL_KEY=settings.INTERNAL_API_KEY)

    def vote(self, value=1, voter=None, target=None):
        body = {
            "voter_id": str((voter or self.voter).pk),
            "target_id": str((target or self.target).pk),
            "value": value,
        }
        return self.client.post(PATH, body, format="json")

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)

    def past_vote(self, ago, value=1, voter=None, target=None):
        return PopularityVote.objects.create(
            voter=voter or self.voter, target=target or self.target, value=value, created_at=timezone.now() - ago
        )


class PopularityVoteTest(PopularityCase):
    def test_a_vote_adds_or_subtracts_one(self):
        response = self.vote(1)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["data"], {"popularity": 1})
        self.assertEqual(self.vote(-1, voter=make_user("second")).data["data"], {"popularity": 0})
        self.assertEqual(self.vote(-1, voter=make_user("third")).data["data"], {"popularity": -1})

    def test_only_one_or_minus_one_is_accepted(self):
        for value in (0, 2, -2, "up", None):
            self.assert_error(self.vote(value), 400, "VALIDATION_ERROR")
        self.assertFalse(PopularityVote.objects.exists())

    def test_the_cooldown_covers_every_target(self):
        self.vote()
        response = self.vote(target=make_user("other"))
        self.assert_error(response, 409, "VOTE_COOLDOWN")
        self.assertEqual(response.data["error"]["message"], "30분 뒤에 다시 할 수 있습니다.")
        self.assertEqual(PopularityVote.objects.count(), 1)

    def test_the_message_tells_the_minutes_left(self):
        self.past_vote(timedelta(minutes=29, seconds=30))
        self.assertEqual(self.vote().data["error"]["message"], "1분 뒤에 다시 할 수 있습니다.")

    def test_a_vote_is_possible_again_after_thirty_minutes(self):
        self.past_vote(timedelta(minutes=30))
        self.assertEqual(self.vote().data["data"], {"popularity": 2})

    def test_only_the_last_vote_counts_for_the_cooldown(self):
        self.past_vote(timedelta(minutes=1))
        self.past_vote(timedelta(days=1))
        self.assert_error(self.vote(), 409, "VOTE_COOLDOWN")

    def test_receiving_a_vote_does_not_start_a_cooldown(self):
        self.vote()
        self.assertEqual(self.vote(voter=self.target, target=self.voter).status_code, 201)

    def test_voting_for_oneself_is_refused(self):
        self.assert_error(self.vote(target=self.voter), 400, "SELF_VOTE")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.past_vote(timedelta(0), target=self.voter)

    def test_unknown_and_withdrawn_users(self):
        gone = make_user("gone")
        gone.delete()
        self.assert_error(self.vote(target=gone), 404, "NOT_FOUND")
        self.assert_error(self.vote(voter=gone), 404, "NOT_FOUND")
        gone.pk = uuid.uuid4()
        self.assert_error(self.vote(target=gone), 404, "NOT_FOUND")

    def test_the_internal_key_is_required(self):
        self.client.credentials()
        self.assert_error(self.vote(), 401, "INTERNAL_AUTH_FAILED")


class PopularityViewTest(PopularityCase):
    def test_both_the_student_and_others_see_the_sum(self):
        for name in ("a", "b"):
            self.past_vote(timedelta(0), value=-1, voter=make_user(name))
        client = APIClient()
        client.force_authenticate(user=self.target)
        self.assertEqual(client.get("/api/v1/me/profile").data["data"]["popularity"], -2)
        client.force_authenticate(user=self.voter)
        self.assertEqual(client.get(f"/api/v1/students/{self.target.pk}").data["data"]["popularity"], -2)
        self.assertEqual(client.get("/api/v1/me/profile").data["data"]["popularity"], 0)


class PopularityRaceTest(TransactionTestCase):
    def run_together(self, *jobs):
        gate = threading.Barrier(len(jobs))
        results = []

        def run(job):
            try:
                gate.wait(timeout=10)
                results.append(services.vote_popularity(*job)["popularity"])
            except ApiError as error:
                results.append(error.error_code)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        return results

    def test_votes_at_the_same_time_count_once(self):
        voter = make_user("voter")
        targets = [make_user(f"target{n}") for n in range(4)]
        results = self.run_together(*[(voter.pk, target.pk, 1) for target in targets])
        self.assertCountEqual(results, [1, "VOTE_COOLDOWN", "VOTE_COOLDOWN", "VOTE_COOLDOWN"])
        self.assertEqual(PopularityVote.objects.count(), 1)

    def test_voting_for_each_other_at_the_same_time(self):
        one, two = make_user("one"), make_user("two")
        self.assertEqual(self.run_together((one.pk, two.pk, 1), (two.pk, one.pk, 1)), [1, 1])
        self.assertEqual([selectors.get_popularity(user.pk) for user in (one, two)], [1, 1])
