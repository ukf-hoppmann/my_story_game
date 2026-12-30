"""Login, logout, and the question who is signed in.

``login`` and ``callback`` are opened by the browser as pages, so they answer
with redirects, also when something fails.
"""

from __future__ import annotations

from typing import Annotated
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import RedirectResponse

from story_game.api.config import ApiSettings
from story_game.api.dependencies import (
    ADMIN_ROLE,
    SESSION_COOKIE,
    get_authentication,
    require_own_origin,
)
from story_game.api.results import unwrap
from story_game.api.schemas.authentication import LogoutModel, SessionModel
from story_game.application.authentication import (
    AuthenticationErrorKind,
    AuthenticationOperations,
    CompleteLoginRequest,
    EndSessionRequest,
    ResolveSessionRequest,
    StartLoginRequest,
)
from story_game.application.contracts import Failure

AUTH_PATH = "/api/v1/auth"
CALLBACK_PATH = f"{AUTH_PATH}/callback"
LOGIN_COOKIE = "story_game_login"
LOGIN_MARK = "signed_in=1"
_LOGIN_COOKIE_SECONDS = 10 * 60

router = APIRouter(prefix="/api/v1", tags=["authentication"])

Authentication = Annotated[AuthenticationOperations, Depends(get_authentication)]


@router.get(
    "/auth/login",
    status_code=status.HTTP_302_FOUND,
    response_class=RedirectResponse,
    summary="Send the browser to the login of the identity provider",
)
def login(
    request: Request, authentication: Authentication, return_to: str = "/"
) -> RedirectResponse:
    settings = _settings(request)
    result = authentication.start_login.apply(StartLoginRequest(return_to))
    if isinstance(result, Failure):
        return _login_failed(settings)
    response = _redirect(result.data.login_url, status.HTTP_302_FOUND)
    response.set_cookie(
        LOGIN_COOKIE,
        result.data.state,
        max_age=_LOGIN_COOKIE_SECONDS,
        path=AUTH_PATH,
        secure=_is_https(settings),
        httponly=True,
        samesite="lax",
    )
    return response


@router.get(
    "/auth/callback",
    status_code=status.HTTP_303_SEE_OTHER,
    response_class=RedirectResponse,
    summary="Take the identity provider's answer and create the session",
)
def callback(
    request: Request,
    authentication: Authentication,
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
) -> RedirectResponse:
    settings = _settings(request)
    result = authentication.complete_login.apply(
        CompleteLoginRequest(code, state, request.cookies.get(LOGIN_COOKIE))
    )
    if isinstance(result, Failure):
        return _login_failed(settings)
    response = _redirect(
        f"{settings.frontend_url}{_with_login_mark(result.data.return_to)}",
        status.HTTP_303_SEE_OTHER,
    )
    response.set_cookie(
        SESSION_COOKIE,
        result.data.session_id,
        max_age=settings.session_max_hours * 3600,
        path="/",
        secure=_is_https(settings),
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(LOGIN_COOKIE, path=AUTH_PATH)
    return response


@router.post("/auth/logout", summary="End the session")
def logout(
    request: Request,
    response: Response,
    authentication: Authentication,
    _own_origin: Annotated[None, Depends(require_own_origin)],
) -> LogoutModel:
    ended = unwrap(
        authentication.end_session.apply(EndSessionRequest(request.cookies.get(SESSION_COOKIE)))
    )
    response.delete_cookie(SESSION_COOKIE, path="/")
    return LogoutModel(logout_url=ended.logout_url or f"{_settings(request).frontend_url}/")


@router.get("/session", summary="Who is signed in; also answers when nobody is")
def session(request: Request, response: Response, authentication: Authentication) -> SessionModel:
    response.headers["Cache-Control"] = "no-store"
    result = authentication.resolve_session.apply(
        ResolveSessionRequest(request.cookies.get(SESSION_COOKIE))
    )
    if (
        isinstance(result, Failure)
        and result.error.kind is AuthenticationErrorKind.NOT_SIGNED_IN
    ):
        return SessionModel(authenticated=False)
    caller = unwrap(result)
    return SessionModel(
        authenticated=True, username=caller.username, is_admin=ADMIN_ROLE in caller.roles
    )


def _settings(request: Request) -> ApiSettings:
    settings = request.app.state.api_settings
    assert isinstance(settings, ApiSettings)
    return settings


def _with_login_mark(path: str) -> str:
    """Tells the frontend that a login just succeeded.

    If it then finds no session, the browser withholds the cookie, and another
    login would only lead into a loop.
    """
    address = urlsplit(path)
    query = f"{address.query}&{LOGIN_MARK}" if address.query else LOGIN_MARK
    return urlunsplit(address._replace(query=query))


def _is_https(settings: ApiSettings) -> bool:
    return settings.public_url.startswith("https://")


def _redirect(url: str, status_code: int) -> RedirectResponse:
    return RedirectResponse(url, status_code, headers={"Cache-Control": "no-store"})


def _login_failed(settings: ApiSettings) -> RedirectResponse:
    """The reason is in the log; the page only learns that it did not work."""
    response = _redirect(f"{settings.frontend_url}/?login_error=1", status.HTTP_303_SEE_OTHER)
    response.delete_cookie(LOGIN_COOKIE, path=AUTH_PATH)
    return response
