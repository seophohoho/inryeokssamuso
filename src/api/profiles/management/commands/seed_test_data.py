from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import models, transaction
from django.utils import timezone

from accounts.models import User
from contests.models import Contest
from profiles import seed_data
from profiles.models import Profile, ProfileProject, ProfileTechnology
from recommendations.models import RecommendationItem, RecommendationRequest
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology


def hard_delete(queryset):
    return models.QuerySet.delete(queryset)


class Command(BaseCommand):
    help = "개발용 시험 교육생과 모집글을 넣는다. 닉네임이 seed_로 시작하는 계정만 다루며 로그인할 수 없다."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="시험 데이터를 지운다.")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("개발 환경(DJANGO_DEBUG=true)에서만 실행할 수 있다.")
        with transaction.atomic():
            if options["clear"]:
                self.clear()
                return
            self.fill()

    def seed_users(self):
        return User.all_objects.filter(nickname__startswith=seed_data.PREFIX)

    def clear(self):
        users = self.seed_users()
        posts = RecruitmentPost.all_objects.filter(author__in=users)
        profiles = Profile.objects.filter(user__in=users)
        requests = RecommendationRequest.objects.filter(
            models.Q(requester__in=users) | models.Q(post__in=posts)
        )
        items = RecommendationItem.objects.filter(
            models.Q(request__in=requests) | models.Q(target_user__in=users) | models.Q(target_post__in=posts)
        )
        hard_delete(items)
        hard_delete(requests)
        hard_delete(RecruitmentPostTechnology.objects.filter(post__in=posts))
        hard_delete(posts)
        hard_delete(ProfileTechnology.objects.filter(profile__in=profiles))
        hard_delete(ProfileProject.all_objects.filter(profile__in=profiles))
        hard_delete(profiles)
        count = users.count()
        hard_delete(users)
        self.stdout.write(f"시험 교육생 {count}명과 딸린 데이터를 지웠다.")

    def post_kind(self, contest):
        if contest is None:
            return RecruitmentPost.Kind.PROJECT
        if contest.kind == Contest.Kind.HACKATHON:
            return RecruitmentPost.Kind.HACKATHON
        return RecruitmentPost.Kind.CONTEST

    def fill(self):
        technologies = {technology.name: technology for technology in Technology.objects.all()}
        missing = {
            name
            for row in seed_data.STUDENTS
            for name in row[4]
            if name not in technologies
        } | {name for post in seed_data.POSTS for name in post[4] if name not in technologies}
        if missing:
            raise CommandError(f"기술 목록에 없는 이름이 있다: {sorted(missing)}. 기술 마이그레이션이 적용됐는지 확인한다.")
        now = timezone.now()
        users = {}
        for index, (name, status, roles, domains, techs, introduction, projects) in enumerate(seed_data.STUDENTS, start=1):
            nickname = f"{seed_data.PREFIX}{name}"
            user, _ = User.all_objects.update_or_create(
                login_id=nickname,
                defaults={
                    "nickname": nickname,
                    "mattermost_username": nickname,
                    "mattermost_verified_at": now,
                    "privacy_consented_at": now,
                    "deleted_at": None,
                },
            )
            user.set_unusable_password()
            user.save(update_fields=["password"])
            profile, _ = Profile.objects.update_or_create(
                user=user,
                defaults={
                    "introduction": introduction,
                    "participation_status": status,
                    "campus": "DAEJEON",
                    "cohort": 16 + index % 2,
                    "class_no": 1 + index % 6,
                    "onboarded_at": now,
                    "desired_roles": roles,
                    "interest_domains": domains,
                },
            )
            for technology in techs:
                ProfileTechnology.objects.get_or_create(profile=profile, technology=technologies[technology])
            ProfileProject.all_objects.filter(profile=profile).update(deleted_at=now)
            for title, description, role in projects:
                ProfileProject.objects.create(profile=profile, title=title, description=description, role=role)
            users[name] = user
        posts = 0
        for author, title, description, roles, techs, contest_keyword, status in seed_data.POSTS:
            contest = (
                Contest.objects.filter(source_title__icontains=contest_keyword, is_dev_related=True).first()
                if contest_keyword
                else None
            )
            post, created = RecruitmentPost.objects.update_or_create(
                author=users[author],
                title=title,
                defaults={
                    "description": description,
                    "kind": self.post_kind(contest),
                    "roles": roles,
                    "status": status,
                    "contest": contest,
                    "closed_at": now if status == "CLOSED" else None,
                },
            )
            posts += created
            for technology in techs:
                RecruitmentPostTechnology.objects.get_or_create(post=post, technology=technologies[technology])
        self.stdout.write(f"시험 교육생 {len(users)}명과 모집글 {len(seed_data.POSTS)}건을 넣었다(새 모집글 {posts}건).")
