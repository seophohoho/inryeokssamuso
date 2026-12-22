from django.db.models import Case, F, IntegerField, Prefetch, Q, Value, When
from django.utils import timezone

from contests.models import Contest, ContestTechnology
from technologies import selectors as technology_selectors

SEARCH_FIELDS = ("source_title", "summary", "source_description", "field_raw", "prize")


def _base_queryset():
    return Contest.objects.prefetch_related("contest_technologies__technology__aliases")


def search_contests(
    *,
    keyword=None,
    kind=None,
    technology_ids=None,
    eligibility=None,
    field=None,
    region=None,
    dev_only=True,
    open_only=False,
    sort="latest",
    page=1,
    size=20,
):
    today = timezone.localdate()
    contests = Contest.objects.all()
    if dev_only:
        contests = contests.filter(is_dev_related=True)
    if kind:
        contests = contests.filter(kind=kind)
    if technology_ids:
        contests = contests.filter(contest_technologies__technology_id__in=technology_ids).distinct()
    if eligibility:
        contests = contests.filter(eligibility__contains=[eligibility])
    if field:
        contests = contests.filter(field__contains=[field])
    if region:
        contests = contests.filter(region=region)
    if open_only:
        contests = contests.filter(apply_ends_on__gte=today)
    words = (keyword or "").split()
    if words:
        matched = Q()
        for word in words:
            for name in SEARCH_FIELDS:
                matched |= Q(**{f"{name}__icontains": word})
        contests = contests.filter(matched)
    total = contests.count()
    start = (page - 1) * size
    named_links = ContestTechnology.objects.select_related("technology").prefetch_related("technology__aliases")
    found = _order(contests, sort, today).prefetch_related(
        Prefetch("contest_technologies", queryset=named_links)
    )[start : start + size]
    return [_summary(contest) for contest in found], total


def get_contest(contest_id):
    return _base_queryset().filter(id=contest_id).first()


def is_closed(contest):
    return contest.apply_ends_on is not None and contest.apply_ends_on < timezone.localdate()


def _order(contests, sort, today):
    if sort == "deadline":
        group = Case(
            When(apply_ends_on__isnull=True, then=Value(2)),
            When(apply_ends_on__lt=today, then=Value(1)),
            default=Value(0),
            output_field=IntegerField(),
        )
        return contests.annotate(deadline_group=group).order_by(
            "deadline_group", F("apply_ends_on").asc(nulls_last=True), "id"
        )
    return contests.order_by(F("source_published_at").desc(nulls_last=True), "id")


def _summary(contest):
    links = sorted(contest.contest_technologies.all(), key=lambda link: link.technology.name)
    published = contest.source_published_at
    return {
        "id": str(contest.pk),
        "source_title": contest.source_title,
        "kind": contest.kind,
        "summary": contest.summary,
        "organizer": contest.organizer,
        "apply_starts_on": contest.apply_starts_on.isoformat() if contest.apply_starts_on else None,
        "apply_ends_on": contest.apply_ends_on.isoformat() if contest.apply_ends_on else None,
        "technologies": [technology_selectors.to_item(link.technology) for link in links],
        "eligibility": contest.eligibility or [],
        "field": contest.field or [],
        "region": contest.region,
        "source_published_at": timezone.localtime(published).isoformat() if published else None,
    }
