"""Transport shapes for login and session."""

from __future__ import annotations

from .common import APIModel


class SessionModel(APIModel):
    """Who is signed in. The backend enforces the admin role itself on every request."""

    authenticated: bool
    username: str | None = None
    is_admin: bool = False


class LogoutModel(APIModel):
    logout_url: str
    """Where the browser goes next, so the provider ends its session as well."""
