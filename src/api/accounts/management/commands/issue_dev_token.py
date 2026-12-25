from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from accounts.tokens import issue_access_token


class Command(BaseCommand):
    help = "개발용 접속 토큰을 발급한다. 출력값을 access_token 쿠키에 넣어 쓴다."

    def add_arguments(self, parser):
        parser.add_argument("login_id")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("개발 환경(DJANGO_DEBUG=true)에서만 실행할 수 있다.")
        user = User.objects.filter(login_id=options["login_id"]).first()
        if user is None:
            raise CommandError("그런 계정이 없다.")
        self.stdout.write(issue_access_token(user.pk, user.session_id))
