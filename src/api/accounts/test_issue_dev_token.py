from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from accounts.models import User
from accounts.tokens import read_access_token


def issue(login_id):
    out = StringIO()
    call_command("issue_dev_token", login_id, stdout=out)
    return out.getvalue().strip()


class IssueDevTokenTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            login_id="token_user",
            nickname="token_user",
            mattermost_username="token_user",
            mattermost_verified_at="2026-12-01T00:00:00Z",
            privacy_consented_at="2026-12-01T00:00:00Z",
        )

    @override_settings(DEBUG=True)
    def test_issues_token_for_the_user(self):
        self.assertEqual(read_access_token(issue("token_user")), (self.user.pk, self.user.session_id))

    @override_settings(DEBUG=False)
    def test_refuses_outside_development(self):
        with self.assertRaises(CommandError):
            issue("token_user")

    @override_settings(DEBUG=True)
    def test_refuses_withdrawn_user(self):
        self.user.delete()
        with self.assertRaises(CommandError):
            issue("token_user")
