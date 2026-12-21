from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from collection.models import CollectionRun
from github_data.models import GithubAccount, GithubAuthorization, GithubDailyContribution, GithubRepository

CONTRIBUTION_WINDOW = timedelta(days=365)
PENDING = "PENDING"
SYNC_STATUS = {
    CollectionRun.Status.RUNNING: "COLLECTING",
    CollectionRun.Status.SUCCEEDED: "SUCCEEDED",
    CollectionRun.Status.FAILED: "FAILED",
}


def get_authorization(user_id):
    pending = GithubAuthorization.objects.filter(user_id=user_id, expires_at__gt=timezone.now()).first()
    if pending is None:
        return None
    return {"login": pending.login, "expires_at": timezone.localtime(pending.expires_at).isoformat()}


def get_link_detail(user_id):
    account = GithubAccount.objects.filter(user_id=user_id).first()
    if account is None:
        return None
    run = (
        CollectionRun.objects.filter(github_account=account, started_at__gte=account.consented_at)
        .order_by("-started_at")
        .first()
    )
    return {
        "login": account.login,
        "consented_at": timezone.localtime(account.consented_at).isoformat(),
        "sync_status": SYNC_STATUS[run.status] if run else PENDING,
        "last_synced_at": timezone.localtime(account.last_synced_at).isoformat() if account.last_synced_at else None,
        "repository_count": GithubRepository.objects.filter(github_account=account).count(),
        "total_contributions": sum_contributions(account),
        "error_message": run.error_message if run and run.status == CollectionRun.Status.FAILED else None,
    }


def sum_contributions(account):
    if account.last_synced_at is None:
        return 0
    total = _recent_contributions(account).aggregate(total=Sum("contribution_count"))["total"]
    return total or 0


def list_contributions(account):
    if account.last_synced_at is None:
        return []
    days = _recent_contributions(account).filter(contribution_count__gt=0).order_by("contributed_on")
    return [{"date": day.contributed_on.isoformat(), "count": day.contribution_count} for day in days]


def _recent_contributions(account):
    return GithubDailyContribution.objects.filter(
        github_account=account, contributed_on__gt=timezone.localdate() - CONTRIBUTION_WINDOW
    )
