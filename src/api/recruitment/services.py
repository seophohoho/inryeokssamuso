from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from common.exceptions import ApiError
from contests import selectors as contest_selectors
from recruitment.models import RecruitmentPost, RecruitmentPostTechnology
from technologies import selectors as technology_selectors

POST_FIELDS = ("kind", "title", "description", "roles", "contest_id", "external_url")


def create_post(author_id, data):
    _check_technologies(data["technology_ids"])
    _check_contest(data["contest_id"])
    with transaction.atomic():
        post = RecruitmentPost.objects.create(
            author_id=author_id,
            status=RecruitmentPost.Status.OPEN,
            **{field: data[field] for field in POST_FIELDS},
        )
        _add_technologies(post, data["technology_ids"])
    return post


def update_post(user_id, post_id, data):
    with transaction.atomic():
        post = _lock_own_post(user_id, post_id, "작성자만 수정할 수 있습니다.")
        _refuse_closed_contest(post.contest, "공모전 접수가 마감되어 모집글을 수정할 수 없습니다.")
        _check_technologies(data["technology_ids"])
        if data["contest_id"] != post.contest_id:
            _check_contest(data["contest_id"])
        for field in POST_FIELDS:
            setattr(post, field, data[field])
        post.save(update_fields=POST_FIELDS)
        RecruitmentPostTechnology.objects.filter(post=post).delete()
        _add_technologies(post, data["technology_ids"])
    return post


def change_status(user_id, post_id, status):
    with transaction.atomic():
        post = _lock_own_post(user_id, post_id, "작성자만 마감할 수 있습니다.")
        if post.status != status:
            if status == RecruitmentPost.Status.OPEN:
                _refuse_closed_contest(post.contest, "공모전 접수가 마감되어 다시 모집할 수 없습니다.")
            post.status = status
            post.closed_at = timezone.now() if status == RecruitmentPost.Status.CLOSED else None
            post.save(update_fields=["status", "closed_at"])
    return post


def delete_post(user_id, post_id):
    with transaction.atomic():
        _lock_own_post(user_id, post_id, "작성자만 삭제할 수 있습니다.").delete()


def _lock_own_post(user_id, post_id, forbidden_message):
    post = RecruitmentPost.objects.select_for_update(no_key=True).filter(pk=post_id).first()
    if post is None:
        raise ApiError("NOT_FOUND", "모집글이 없습니다.", 404)
    if post.author_id != user_id:
        raise ApiError("FORBIDDEN", forbidden_message, 403)
    return post


def _check_technologies(technology_ids):
    if technology_selectors.count_existing(technology_ids) != len(technology_ids):
        raise ValidationError({"technology_ids": ["존재하지 않는 기술이 있습니다."]})


def _check_contest(contest_id):
    if contest_id is None:
        return
    contest = contest_selectors.get_contest(contest_id)
    if contest is None:
        raise ApiError("NOT_FOUND", "공모전이 없습니다.", 404)
    _refuse_closed_contest(contest, "접수가 마감된 공모전으로는 모집글을 쓸 수 없습니다.")


def _refuse_closed_contest(contest, message):
    if contest is not None and contest_selectors.is_closed(contest):
        raise ApiError("CONTEST_CLOSED", message, 409)


def _add_technologies(post, technology_ids):
    RecruitmentPostTechnology.objects.bulk_create(
        [RecruitmentPostTechnology(post=post, technology_id=technology_id) for technology_id in technology_ids]
    )
