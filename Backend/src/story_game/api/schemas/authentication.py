"""Transport shapes for login and session."""

from __future__ import annotations

from pydantic import Field

from .common import APIModel


class SessionModel(APIModel):
    """Who is signed in. The backend enforces the admin role itself on every request."""

    authenticated: bool
    username: str | None = None
    is_admin: bool = False


class LogoutModel(APIModel):
    logout_url: str
    """Where the browser goes next, so the provider ends its session as well."""


class AppSessionRequestModel(APIModel):
    code: str = Field(min_length=1, max_length=200)
    """The one-time code from the way back into the app."""
    verifier: str = Field(min_length=1, max_length=200)
    """The secret whose hash was sent as ``app_challenge``."""


class AppSessionModel(APIModel):
    session_token: str
    """Sent by the app as ``Authorization: Bearer <token>``."""
