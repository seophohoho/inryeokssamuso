from contests import search
from contests.models import Contest


def _base_queryset():
    return Contest.objects.prefetch_related("contest_technologies__technology")


def search_contests(**params):
    return search.search_contests(**params)


def get_contest(contest_id):
    return _base_queryset().filter(id=contest_id).first()
