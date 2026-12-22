from activity.models import ClientMode


def client_mode(request):
    mode = request.headers.get("X-Client-Mode")
    return mode if mode in ClientMode.values else ClientMode.WEB.value
