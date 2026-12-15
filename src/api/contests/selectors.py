from django.db.models import BooleanField, ExpressionWrapper, F, Q
from django.utils import timezone

from contests.models import Contest


def _base_queryset():
    return Contest.objects.prefetch_related("contest_technologies__technology")


def search_contests(
    keyword=None,
    kind=None,
    technology_ids=None,
    dev_only=True,
    open_only=False,
    sort="latest",
    page=1,
    size=20,
):
    queryset = _base_queryset()
    today = timezone.localdate()
    if dev_only:
        queryset = queryset.filter(is_dev_related=True)
    if keyword:
        queryset = queryset.filter(
            Q(source_title__icontains=keyword)
            | Q(summary__icontains=keyword)
            | Q(source_description__icontains=keyword)
        )
    if kind:
        queryset = queryset.filter(kind=kind)
    if technology_ids:
        matched = Contest.objects.filter(
            contest_technologies__technology_id__in=technology_ids
        ).values("id")
        queryset = queryset.filter(id__in=matched)
    if open_only:
        queryset = queryset.filter(apply_ends_on__gte=today)
    if sort == "deadline":
        ended = ExpressionWrapper(Q(apply_ends_on__lt=today), output_field=BooleanField())
        queryset = queryset.order_by(
            ended, F("apply_ends_on").asc(nulls_last=True), "id"
        )
    else:
        queryset = queryset.order_by(F("source_published_at").desc(nulls_last=True), "id")
    total = queryset.count()
    start = (page - 1) * size
    return list(queryset[start:start + size]), total


def get_contest(contest_id):
    return _base_queryset().filter(id=contest_id).first()
