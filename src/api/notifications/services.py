from django.utils import timezone

from notifications import mattermost
from notifications.models import NotificationLog

Status = NotificationLog.Status


def open_log(kind, recipient, *, join_request=None, join_proposal=None):
    withdrawn = recipient.deleted_at is not None
    return NotificationLog.objects.create(
        recipient=recipient,
        kind=kind,
        join_request=join_request,
        join_proposal=join_proposal,
        status=Status.FAILED if withdrawn else Status.PENDING,
        attempt_count=0,
        error_message="recipient has withdrawn" if withdrawn else None,
    )


def deliver(log, text):
    if log.status != Status.PENDING:
        return log.status
    log.attempt_count += 1
    try:
        mattermost.send_direct_message(log.recipient.mattermost_username, text)
    except mattermost.MattermostError as error:
        log.status = Status.FAILED
        log.error_message = f"{type(error).__name__}: {error}"
    else:
        log.status = Status.SENT
        log.sent_at = timezone.now()
    log.save(update_fields=["status", "attempt_count", "error_message", "sent_at"])
    return log.status
