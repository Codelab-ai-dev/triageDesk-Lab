import hmac
from dataclasses import dataclass

from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request


@dataclass(frozen=True)
class ApiClient:
    """The trusted server-side caller (the SvelteKit server), not a person.

    DRF's permission classes need a user-like object with ``is_authenticated``;
    there is no database row behind this one.
    """

    is_authenticated: bool = True


class SharedTokenAuthentication(BaseAuthentication):
    """Authenticate with ``Authorization: Bearer <DJANGO_API_TOKEN>``.

    Browsers never reach Django: the SvelteKit server calls it over the Docker
    network and holds the token. A missing header yields no credentials, so
    ``IsAuthenticated`` rejects the request; a wrong token fails immediately.
    Both answer 401 because ``authenticate_header`` is defined.
    """

    keyword = b"bearer"

    def authenticate(self, request: Request) -> tuple[ApiClient, None] | None:
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != self.keyword:
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Invalid Authorization header.")
        # Compare bytes: compare_digest raises TypeError on non-ASCII str.
        if not hmac.compare_digest(parts[1], settings.API_TOKEN.encode()):
            raise AuthenticationFailed("Invalid token.")
        return ApiClient(), None

    def authenticate_header(self, request: Request) -> str:
        return "Bearer"
