import logging


class UserFilter(logging.Filter):
    def filter(self, record):
        if not hasattr(record, "user_id"):
            record.user_id = _user_id(getattr(record, "request", None))
        return True


def _user_id(request):
    try:
        return request.user.pk or "-"
    except Exception:
        return "-"
