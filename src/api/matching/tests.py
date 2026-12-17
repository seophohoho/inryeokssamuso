import threading
import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts.models import User
from common.exceptions import ApiError
from matching import selectors, services
from matching.models import JoinProposal, JoinRequest, MatchStatus
from notifications import mattermost
from notifications.models import NotificationLog
from recruitment.models import RecruitmentPost


def make_user(name):
    now = timezone.now()
    return User.objects.create(
        login_id=name, nickname=name, mattermost_username=f"{name}_mm", mattermost_verified_at=now, privacy_consented_at=now
    )


def make_post(author, **values):
    defaults = {"title": "교육 서비스", "description": "설명", "headcount": 2, "status": "OPEN"}
    return RecruitmentPost.objects.create(author=author, **{**defaults, **values})


def client_of(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class MatchingCase(APITestCase):
    def setUp(self):
        patcher = mock.patch.object(mattermost, "send_direct_message")
        self.send = patcher.start()
        self.addCleanup(patcher.stop)
        self.author = make_user("author")
        self.student = make_user("student")
        self.other = make_user("other")
        self.post = make_post(self.author)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)
        self.assertIsNone(response.data["data"])

    def request(self, user=None, post=None, body=None):
        path = f"/api/v1/recruitment-posts/{(post or self.post).pk}/join-requests"
        return client_of(user or self.student).post(path, body or {}, format="json")

    def propose(self, invitee=None, user=None, post=None, **body):
        path = f"/api/v1/recruitment-posts/{(post or self.post).pk}/join-proposals"
        body = {"invitee_id": str((invitee or self.student).pk), **body}
        return client_of(user or self.author).post(path, body, format="json")

    def patch_request(self, match, user, status):
        return client_of(user).patch(f"/api/v1/join-requests/{match.pk}", {"status": status}, format="json")

    def patch_proposal(self, match, user, status):
        return client_of(user).patch(f"/api/v1/join-proposals/{match.pk}", {"status": status}, format="json")

    def make_request(self, user=None, post=None, status="PENDING"):
        return JoinRequest.objects.create(post=post or self.post, applicant=user or self.student, status=status)

    def make_proposal(self, user=None, post=None, status="PENDING"):
        return JoinProposal.objects.create(post=post or self.post, invitee=user or self.student, status=status)


class LoginRequiredTest(APITestCase):
    def test_all_endpoints_need_login(self):
        some_id = uuid.uuid4()
        for method, path in [
            ("post", f"recruitment-posts/{some_id}/join-requests"),
            ("get", f"recruitment-posts/{some_id}/join-requests"),
            ("get", "me/join-requests"),
            ("patch", f"join-requests/{some_id}"),
            ("post", f"recruitment-posts/{some_id}/join-proposals"),
            ("get", f"recruitment-posts/{some_id}/join-proposals"),
            ("get", "me/join-proposals"),
            ("patch", f"join-proposals/{some_id}"),
        ]:
            response = getattr(self.client, method)(f"/api/v1/{path}", {}, format="json")
            self.assertEqual(response.status_code, 401, path)


class CreateJoinRequestTest(MatchingCase):
    def test_request_is_saved_and_the_author_is_told(self):
        response = self.request(body={"message": "백엔드로 참여하고 싶습니다."})
        self.assertEqual(response.status_code, 201)
        join_request = JoinRequest.objects.get()
        self.assertEqual(
            response.data["data"],
            {
                "join_request": {
                    "id": str(join_request.pk),
                    "status": "PENDING",
                    "message": "백엔드로 참여하고 싶습니다.",
                    "post": {
                        "id": str(self.post.pk),
                        "title": "교육 서비스",
                        "status": "OPEN",
                        "is_deleted": False,
                    },
                    "applicant": {
                        "user_id": str(self.student.pk),
                        "nickname": "student",
                        "mattermost_username": "student_mm",
                    },
                    "created_at": timezone.localtime(join_request.created_at).isoformat(),
                    "responded_at": None,
                },
                "notification_status": "SENT",
            },
        )
        username, text = self.send.call_args.args
        self.assertEqual(username, "author_mm")
        self.assertIn("백엔드로 참여하고 싶습니다.", text)
        log = NotificationLog.objects.get()
        self.assertEqual((log.kind, log.status, log.attempt_count), ("JOIN_REQUEST", "SENT", 1))
        self.assertEqual((log.recipient_id, log.join_request_id), (self.author.pk, join_request.pk))

    def test_message_is_optional(self):
        for number, body in enumerate([{}, {"message": None}, {"message": "  "}]):
            response = self.request(user=make_user(f"user{number}"), body=body)
            self.assertEqual(response.status_code, 201)
            self.assertIsNone(response.data["data"]["join_request"]["message"])

    def test_message_stops_at_500_characters(self):
        self.assert_error(self.request(body={"message": "가" * 501}), 400, "VALIDATION_ERROR")
        self.assertEqual(self.request(body={"message": "가" * 500}).status_code, 201)

    def test_dm_failure_still_saves_the_request(self):
        self.send.side_effect = mattermost.MattermostUnavailable("timed out")
        response = self.request()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"]["notification_status"], "FAILED")
        self.assertEqual(JoinRequest.objects.get().status, "PENDING")
        self.assertEqual(NotificationLog.objects.get().status, "FAILED")

    def test_withdrawn_author_can_be_asked_but_gets_no_dm(self):
        self.author.delete()
        response = self.request()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"]["notification_status"], "FAILED")
        self.send.assert_not_called()

    def test_full_post_still_accepts_requests(self):
        post = make_post(self.author, headcount=1)
        self.make_request(user=self.other, post=post, status="ACCEPTED")
        self.assertEqual(self.request(post=post).status_code, 201)

    def test_refusals(self):
        deleted = make_post(self.author)
        deleted.delete()
        self.assert_error(self.request(user=self.author), 400, "OWN_POST")
        self.assert_error(self.request(post=deleted), 404, "NOT_FOUND")
        self.assert_error(self.request(post=RecruitmentPost(pk=uuid.uuid4())), 404, "NOT_FOUND")
        self.assert_error(self.request(post=make_post(self.author, status="CLOSED")), 409, "POST_CLOSED")
        self.assertFalse(JoinRequest.objects.exists())
        self.send.assert_not_called()

    def test_second_pending_request_is_refused(self):
        self.request()
        self.assert_error(self.request(), 409, "DUPLICATE_REQUEST")
        self.assertEqual(JoinRequest.objects.count(), 1)
        self.assertEqual(NotificationLog.objects.count(), 1)
        self.assertEqual(self.send.call_count, 1)

    def test_can_ask_again_after_rejection_or_cancel(self):
        self.make_request(status="REJECTED")
        self.make_request(status="CANCELED")
        self.assertEqual(self.request().status_code, 201)

    def test_members_cannot_ask(self):
        self.make_request(status="ACCEPTED")
        self.make_proposal(user=self.other, status="ACCEPTED")
        self.assert_error(self.request(), 409, "ALREADY_MEMBER")
        self.assert_error(self.request(user=self.other), 409, "ALREADY_MEMBER")


class CreateJoinProposalTest(MatchingCase):
    def test_proposal_is_saved_and_the_student_is_told(self):
        response = self.propose(message="함께하실래요?")
        self.assertEqual(response.status_code, 201)
        data = response.data["data"]
        self.assertEqual(data["notification_status"], "SENT")
        self.assertEqual(data["join_proposal"]["status"], "PENDING")
        self.assertEqual(data["join_proposal"]["message"], "함께하실래요?")
        self.assertEqual(data["join_proposal"]["invitee"]["user_id"], str(self.student.pk))
        self.assertNotIn("applicant", data["join_proposal"])
        username, text = self.send.call_args.args
        self.assertEqual(username, "student_mm")
        self.assertIn("함께하실래요?", text)
        log = NotificationLog.objects.get()
        self.assertEqual((log.kind, log.recipient_id), ("JOIN_PROPOSAL", self.student.pk))
        self.assertEqual(str(log.join_proposal_id), data["join_proposal"]["id"])

    def test_refusals(self):
        withdrawn = make_user("withdrawn")
        withdrawn.delete()
        deleted = make_post(self.author)
        deleted.delete()
        self.assert_error(self.propose(user=self.other), 403, "FORBIDDEN")
        self.assert_error(self.propose(invitee=self.author), 400, "OWN_POST")
        self.assert_error(self.propose(invitee=withdrawn), 404, "NOT_FOUND")
        self.assert_error(self.propose(invitee=User(pk=uuid.uuid4())), 404, "NOT_FOUND")
        self.assert_error(self.propose(post=deleted), 404, "NOT_FOUND")
        self.assert_error(self.propose(post=make_post(self.author, status="CLOSED")), 409, "POST_CLOSED")
        self.assert_error(self.propose(message="가" * 501), 400, "VALIDATION_ERROR")
        self.assert_error(self.propose(invitee_id="not-a-uuid"), 400, "VALIDATION_ERROR")
        self.assertFalse(JoinProposal.objects.exists())
        self.send.assert_not_called()

    def test_duplicates_and_members_are_refused(self):
        self.propose()
        self.assert_error(self.propose(), 409, "DUPLICATE_PROPOSAL")
        self.make_request(user=self.other, status="ACCEPTED")
        self.assert_error(self.propose(invitee=self.other), 409, "ALREADY_MEMBER")


class ChangeJoinRequestTest(MatchingCase):
    def test_accept_makes_a_member_and_touches_the_post(self):
        join_request = self.make_request()
        before = timezone.now() - timedelta(days=1)
        RecruitmentPost.objects.filter(pk=self.post.pk).update(updated_at=before)
        response = self.patch_request(join_request, self.author, "ACCEPTED")
        self.assertEqual(response.status_code, 200)
        data = response.data["data"]
        self.assertEqual((data["join_request"]["status"], data["notification_status"]), ("ACCEPTED", "SENT"))
        self.assertIsNotNone(data["join_request"]["responded_at"])
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, "ACCEPTED")
        self.assertTrue(selectors.is_member(self.post.pk, self.student.pk))
        self.post.refresh_from_db()
        self.assertGreater(self.post.updated_at, before)
        self.assertEqual(self.post.status, "OPEN")
        log = NotificationLog.objects.get()
        self.assertEqual((log.kind, log.recipient_id), ("REQUEST_RESPONSE", self.student.pk))

    def test_reject_tells_the_applicant_and_leaves_the_post(self):
        before = self.post.updated_at
        response = self.patch_request(self.make_request(), self.author, "REJECTED")
        self.assertEqual(response.data["data"]["join_request"]["status"], "REJECTED")
        self.assertIn("거절", self.send.call_args.args[1])
        self.post.refresh_from_db()
        self.assertEqual(self.post.updated_at, before)

    def test_cancel_sends_and_records_nothing(self):
        response = self.patch_request(self.make_request(), self.student, "CANCELED")
        self.assertEqual(response.status_code, 200)
        data = response.data["data"]
        self.assertEqual((data["join_request"]["status"], data["notification_status"]), ("CANCELED", None))
        self.assertIsNone(data["join_request"]["responded_at"])
        self.send.assert_not_called()
        self.assertFalse(NotificationLog.objects.exists())

    def test_roles(self):
        join_request = self.make_request()
        for user, status in [
            (self.student, "ACCEPTED"),
            (self.student, "REJECTED"),
            (self.author, "CANCELED"),
            (self.other, "ACCEPTED"),
            (self.other, "CANCELED"),
        ]:
            self.assert_error(self.patch_request(join_request, user, status), 403, "FORBIDDEN")
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, "PENDING")

    def test_bad_input(self):
        self.assert_error(self.patch_request(self.make_request(), self.author, "PENDING"), 400, "VALIDATION_ERROR")
        self.assert_error(self.patch_request(JoinRequest(pk=uuid.uuid4()), self.author, "ACCEPTED"), 404, "NOT_FOUND")

    def test_settled_request_cannot_change(self):
        for settled in ("ACCEPTED", "REJECTED", "CANCELED"):
            join_request = self.make_request(status=settled)
            self.assert_error(self.patch_request(join_request, self.author, "ACCEPTED"), 409, "ALREADY_RESPONDED")
            self.assert_error(self.patch_request(join_request, self.author, "REJECTED"), 409, "ALREADY_RESPONDED")
            self.assert_error(self.patch_request(join_request, self.student, "CANCELED"), 409, "ALREADY_RESPONDED")
        self.send.assert_not_called()

    def test_seats_count_requests_and_proposals_together(self):
        self.make_request(user=self.other, status="ACCEPTED")
        self.make_proposal(user=make_user("third"), status="ACCEPTED")
        join_request = self.make_request()
        self.assert_error(self.patch_request(join_request, self.author, "ACCEPTED"), 409, "POST_FULL")
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, "PENDING")
        self.assertEqual(self.patch_request(join_request, self.author, "REJECTED").status_code, 200)

    def test_closed_or_deleted_post_blocks_only_acceptance(self):
        closed = make_post(self.author, status="CLOSED")
        deleted = make_post(self.author)
        deleted.delete()
        for post in (closed, deleted):
            join_request = self.make_request(post=post)
            self.assert_error(self.patch_request(join_request, self.author, "ACCEPTED"), 409, "POST_CLOSED")
            response = self.patch_request(join_request, self.student, "CANCELED")
            self.assertEqual(response.status_code, 200)
            self.assertIs(response.data["data"]["join_request"]["post"]["is_deleted"], post is deleted)

    def test_request_and_proposal_for_one_student_accept_once(self):
        join_request, join_proposal = self.make_request(), self.make_proposal()
        self.assertEqual(self.patch_request(join_request, self.author, "ACCEPTED").status_code, 200)
        self.assert_error(self.patch_proposal(join_proposal, self.student, "ACCEPTED"), 409, "ALREADY_MEMBER")
        join_proposal.refresh_from_db()
        self.assertEqual(join_proposal.status, "PENDING")

    def test_withdrawn_applicant_can_be_accepted_without_dm(self):
        join_request = self.make_request()
        self.student.delete()
        data = self.patch_request(join_request, self.author, "ACCEPTED").data["data"]
        self.assertEqual(data["notification_status"], "FAILED")
        self.assertEqual(
            data["join_request"]["applicant"],
            {"user_id": str(self.student.pk), "nickname": "탈퇴한 사용자", "mattermost_username": None},
        )
        self.send.assert_not_called()
        self.assertEqual(NotificationLog.objects.get().attempt_count, 0)


class ChangeJoinProposalTest(MatchingCase):
    def test_student_answers_and_the_author_is_told(self):
        for number, status in enumerate(("ACCEPTED", "REJECTED")):
            student = make_user(f"user{number}")
            response = self.patch_proposal(self.make_proposal(user=student), student, status)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["data"]["join_proposal"]["status"], status)
            self.assertEqual(response.data["data"]["notification_status"], "SENT")
            self.assertEqual(self.send.call_args.args[0], "author_mm")
        self.assertEqual(selectors.count_accepted(self.post.pk), 1)
        self.assertEqual(
            set(NotificationLog.objects.values_list("kind", "recipient_id")), {("PROPOSAL_RESPONSE", self.author.pk)}
        )

    def test_author_cancels_without_dm(self):
        response = self.patch_proposal(self.make_proposal(), self.author, "CANCELED")
        self.assertEqual(response.data["data"]["join_proposal"]["status"], "CANCELED")
        self.assertIsNone(response.data["data"]["notification_status"])
        self.send.assert_not_called()

    def test_refusals(self):
        join_proposal = self.make_proposal()
        self.assert_error(self.patch_proposal(join_proposal, self.author, "ACCEPTED"), 403, "FORBIDDEN")
        self.assert_error(self.patch_proposal(join_proposal, self.student, "CANCELED"), 403, "FORBIDDEN")
        self.assert_error(self.patch_proposal(JoinProposal(pk=uuid.uuid4()), self.student, "ACCEPTED"), 404, "NOT_FOUND")
        RecruitmentPost.objects.filter(pk=self.post.pk).update(status="CLOSED")
        self.assert_error(self.patch_proposal(join_proposal, self.student, "ACCEPTED"), 409, "POST_CLOSED")
        self.assertEqual(self.patch_proposal(join_proposal, self.student, "REJECTED").status_code, 200)
        self.assert_error(self.patch_proposal(join_proposal, self.student, "REJECTED"), 409, "ALREADY_RESPONDED")

    def test_full_post(self):
        post = make_post(self.author, headcount=1)
        self.make_request(user=self.other, post=post, status="ACCEPTED")
        join_proposal = self.make_proposal(post=post)
        self.assert_error(self.patch_proposal(join_proposal, self.student, "ACCEPTED"), 409, "POST_FULL")


class ListTest(MatchingCase):
    def get(self, user, path, **params):
        return client_of(user).get(f"/api/v1/{path}", params)

    def ids(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        return [item["id"] for item in response.data["data"]["items"]]

    def test_author_sees_requests_and_proposals_newest_first(self):
        for kind, make in (("join-requests", self.make_request), ("join-proposals", self.make_proposal)):
            path = f"recruitment-posts/{self.post.pk}/{kind}"
            old, new = make(), make(user=self.other, status="REJECTED")
            type(old).objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(hours=1))
            make(post=make_post(self.author))
            response = self.get(self.author, path)
            self.assertEqual(self.ids(response), [str(new.pk), str(old.pk)])
            self.assertEqual(response.data["meta"], {"page": 1, "size": 20, "total": 2})
            self.assertEqual(self.ids(self.get(self.author, path, status="PENDING")), [str(old.pk)])
            self.assertEqual(self.ids(self.get(self.author, path, page=2, size=1)), [str(old.pk)])
            self.assert_error(self.get(self.student, path), 403, "FORBIDDEN")

    def test_deleted_post_lists_are_gone_but_mine_remain(self):
        join_request = self.make_request()
        self.post.delete()
        self.assert_error(self.get(self.author, f"recruitment-posts/{self.post.pk}/join-requests"), 404, "NOT_FOUND")
        response = self.get(self.student, "me/join-requests")
        self.assertEqual(self.ids(response), [str(join_request.pk)])
        self.assertIs(response.data["data"]["items"][0]["post"]["is_deleted"], True)

    def test_my_lists_show_only_mine(self):
        mine, invited = self.make_request(), self.make_proposal()
        self.make_request(user=self.other)
        self.make_proposal(user=self.other)
        self.assertEqual(self.ids(self.get(self.student, "me/join-requests")), [str(mine.pk)])
        self.assertEqual(self.ids(self.get(self.student, "me/join-proposals")), [str(invited.pk)])
        self.assertEqual(self.ids(self.get(self.author, "me/join-proposals")), [])

    def test_bad_queries(self):
        for params in ({"status": "WRONG"}, {"page": 0}, {"size": 101}, {"size": 0}):
            response = self.get(self.student, "me/join-requests", **params)
            self.assert_error(response, 400, "VALIDATION_ERROR")
            self.assertEqual(list(response.data["error"]["fields"]), list(params))

    def test_page_far_past_the_end_is_empty(self):
        self.make_request()
        self.assertEqual(self.ids(self.get(self.student, "me/join-requests", page=10**30)), [])

    def test_query_count_does_not_grow_with_rows(self):
        for number in range(5):
            self.make_request(user=make_user(f"user{number}"))
        client = client_of(self.author)
        with self.assertNumQueries(3):
            client.get(f"/api/v1/recruitment-posts/{self.post.pk}/join-requests")


class RaceTest(TransactionTestCase):
    def setUp(self):
        patcher = mock.patch.object(mattermost, "send_direct_message")
        self.send = patcher.start()
        self.addCleanup(patcher.stop)
        self.author = make_user("author")
        self.post = make_post(self.author, headcount=1)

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
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return sorted(results)

    def pending(self, name):
        return JoinRequest.objects.create(post=self.post, applicant=make_user(name), status="PENDING")

    def test_one_seat_is_given_once(self):
        requests = [self.pending(f"user{number}") for number in range(4)]
        invitee = make_user("invitee")
        proposal = JoinProposal.objects.create(post=self.post, invitee=invitee, status="PENDING")
        results = self.race(
            *[lambda pk=item.pk: services.change_join_request(self.author, pk, "ACCEPTED") for item in requests],
            lambda: services.change_join_proposal(invitee, proposal.pk, "ACCEPTED"),
        )
        self.assertEqual(results, ["OK"] + ["POST_FULL"] * 4)
        self.assertEqual(selectors.count_accepted(self.post.pk), 1)
        self.assertEqual(self.send.call_count, 1)

    def test_accept_and_cancel_have_one_winner(self):
        for number in range(10):
            RecruitmentPost.objects.filter(pk=self.post.pk).update(headcount=100)
            item = self.pending(f"user{number}")
            results = self.race(
                lambda: services.change_join_request(self.author, item.pk, "ACCEPTED"),
                lambda: services.change_join_request(item.applicant, item.pk, "CANCELED"),
            )
            self.assertEqual(results, ["ALREADY_RESPONDED", "OK"])
            item.refresh_from_db()
            logs = NotificationLog.objects.filter(join_request=item).count()
            self.assertEqual(logs, 1 if item.status == MatchStatus.ACCEPTED else 0)

    def test_same_request_sent_at_once_is_saved_once(self):
        student = make_user("student")
        results = self.race(*[lambda: services.create_join_request(student, self.post.pk, None)] * 4)
        self.assertEqual(results, ["DUPLICATE_REQUEST"] * 3 + ["OK"])
        self.assertEqual(JoinRequest.objects.count(), 1)
        self.assertEqual(self.send.call_count, 1)

    def test_everything_is_committed_before_the_dm(self):
        seen = []

        def look(*_):
            in_transaction = connection.in_atomic_block

            def read():
                log = NotificationLog.objects.select_related("join_request").order_by("-created_at").first()
                seen.append((in_transaction, log.kind, log.status, log.join_request.status))
                connection.close()

            reader = threading.Thread(target=read)
            reader.start()
            reader.join()

        self.send.side_effect = look
        join_request, _ = services.create_join_request(make_user("student"), self.post.pk, None)
        services.change_join_request(self.author, join_request.pk, "ACCEPTED")
        self.assertEqual(
            seen,
            [(False, "JOIN_REQUEST", "PENDING", "PENDING"), (False, "REQUEST_RESPONSE", "PENDING", "ACCEPTED")],
        )
