from rest_framework.authentication import BaseAuthentication


class CookieTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        return None

    def authenticate_header(self, request):
        return "Bearer"
