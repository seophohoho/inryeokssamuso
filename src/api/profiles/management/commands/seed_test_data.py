import random
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import models, transaction
from django.utils import timezone

from accounts.models import User
from activity.models import ActivityEvent
from contests.models import Contest
from profiles import affiliations, choices, seed_data
from profiles.models import PopularityVote, Profile, ProfileProject, ProfileTechnology
from recommendations.models import RecommendationItem, RecommendationRequest
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies.models import Technology

BULK_PREFIX = f"{seed_data.PREFIX}bulk_"
BULK_BATCH_SIZE = 500
BULK_RANDOM_SEED = 0
BULK_CONTEST_LIMIT = 20
BULK_CONTEST_RATIO = 0.3


def hard_delete(queryset):
    return models.QuerySet.delete(queryset)


class Command(BaseCommand):
    help = "개발용 시험 교육생과 모집글을 넣는다. 닉네임이 seed_로 시작하는 계정만 다루며 로그인할 수 없다."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--clear", action="store_true", help="시험 데이터를 지운다.")
        group.add_argument(
            "--bulk",
            type=int,
            metavar="N",
            help="시험 교육생과 모집글을 N건씩 넣는다. 이전 대량 데이터는 지우고 다시 넣는다.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("개발 환경(DJANGO_DEBUG=true)에서만 실행할 수 있다.")
        bulk = options["bulk"]
        if bulk is not None and bulk < 1:
            raise CommandError("--bulk에는 1 이상의 수를 넣는다.")
        with transaction.atomic():
            if options["clear"]:
                self.clear()
            elif bulk:
                self.fill_bulk(bulk)
            else:
                self.fill()

    def seed_users(self):
        return User.all_objects.filter(nickname__startswith=seed_data.PREFIX)

    def clear(self):
        count = self.delete_users(self.seed_users())
        self.stdout.write(f"시험 교육생 {count}명과 딸린 데이터를 지웠다.")

    def delete_users(self, users):
        posts = RecruitmentPost.all_objects.filter(author__in=users)
        profiles = Profile.objects.filter(user__in=users)
        requests = RecommendationRequest.objects.filter(
            models.Q(requester__in=users) | models.Q(post__in=posts)
        )
        items = RecommendationItem.objects.filter(
            models.Q(request__in=requests) | models.Q(target_user__in=users) | models.Q(target_post__in=posts)
        )
        hard_delete(ActivityEvent.objects.filter(user__in=users))
        hard_delete(PopularityVote.objects.filter(models.Q(voter__in=users) | models.Q(target__in=users)))
        hard_delete(items)
        hard_delete(requests)
        hard_delete(RecruitmentPostTechnology.objects.filter(post__in=posts))
        hard_delete(posts)
        hard_delete(ProfileTechnology.objects.filter(profile__in=profiles))
        hard_delete(ProfileProject.all_objects.filter(profile__in=profiles))
        hard_delete(profiles)
        count = users.count()
        hard_delete(users)
        return count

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

    def fill_bulk(self, count):
        technologies = list(Technology.objects.order_by("name"))
        if len(technologies) < 4:
            raise CommandError("기술 목록이 부족하다. 기술 마이그레이션이 적용됐는지 확인한다.")
        self.delete_users(User.all_objects.filter(nickname__startswith=BULK_PREFIX))
        contests = list(
            Contest.objects.filter(is_dev_related=True).order_by("source_title", "pk")[:BULK_CONTEST_LIMIT]
        )
        rng = random.Random(BULK_RANDOM_SEED)
        now = timezone.now()
        password = make_password(None)
        users, profiles, profile_links, posts, post_links = [], [], [], [], []
        for number in range(1, count + 1):
            nickname = f"{BULK_PREFIX}{number:04d}"
            user = User(
                id=uuid.uuid4(),
                login_id=nickname,
                nickname=nickname,
                password=password,
                mattermost_username=nickname,
                mattermost_verified_at=now,
                privacy_consented_at=now,
            )
            owned = rng.sample(technologies, rng.randint(2, 4))
            names = ", ".join(technology.name for technology in owned)
            profile = Profile(
                id=uuid.uuid4(),
                user=user,
                introduction=f"{names}를 다뤄 본 시험용 교육생입니다.",
                participation_status=rng.choice(Profile.ParticipationStatus.values),
                campus=rng.choice(affiliations.campus_codes()),
                cohort=rng.choice(affiliations.cohorts()),
                class_no=rng.choice(affiliations.classes()),
                onboarded_at=now,
                desired_roles=rng.sample(choices.roles(), rng.randint(1, 2)),
                interest_domains=rng.sample(choices.interest_domains(), rng.randint(1, 3)),
            )
            wanted = rng.sample(technologies, rng.randint(2, 4))
            roles = rng.sample(choices.roles(), rng.randint(1, 3))
            contest = rng.choice(contests) if contests and rng.random() < BULK_CONTEST_RATIO else None
            status = rng.choices(RecruitmentPost.Status.values, weights=(4, 1))[0]
            post = RecruitmentPost(
                id=uuid.uuid4(),
                author=user,
                contest=contest,
                kind=self.post_kind(contest),
                title=f"[시험] {roles[0]} 팀원 모집 {number}",
                description=f"{', '.join(technology.name for technology in wanted)}로 함께 만들 팀원을 찾습니다.",
                roles=roles,
                status=status,
                closed_at=now if status == RecruitmentPost.Status.CLOSED else None,
                created_at=now - timedelta(minutes=number),
            )
            users.append(user)
            profiles.append(profile)
            posts.append(post)
            profile_links += [
                ProfileTechnology(id=uuid.uuid4(), profile=profile, technology=technology) for technology in owned
            ]
            post_links += [
                RecruitmentPostTechnology(id=uuid.uuid4(), post=post, technology=technology)
                for technology in wanted
            ]
        User.all_objects.bulk_create(users, batch_size=BULK_BATCH_SIZE)
        Profile.objects.bulk_create(profiles, batch_size=BULK_BATCH_SIZE)
        ProfileTechnology.objects.bulk_create(profile_links, batch_size=BULK_BATCH_SIZE)
        RecruitmentPost.all_objects.bulk_create(posts, batch_size=BULK_BATCH_SIZE)
        RecruitmentPostTechnology.objects.bulk_create(post_links, batch_size=BULK_BATCH_SIZE)
        self.stdout.write(f"대량 시험 교육생 {count}명과 모집글 {count}건을 넣었다.")
