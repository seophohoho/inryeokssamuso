from rest_framework.authentication import BaseAuthentication

from accounts import selectors
from accounts.cookies import ACCESS_COOKIE
from accounts.csrf import enforce_csrf
from accounts.tokens import read_access_token


class CookieTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get(ACCESS_COOKIE)
        if not token:
            return None
        claims = read_access_token(token)
        if claims is None:
            return None
        user_id, session_id = claims
        user = selectors.get_active_user(user_id)
        if user is None or user.session_id != session_id:
            return None
        enforce_csrf(request)
        return user, token

    def authenticate_header(self, request):
        return "Bearer"
