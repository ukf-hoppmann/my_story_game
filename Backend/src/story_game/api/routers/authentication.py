"""Login, logout, and the question who is signed in.

``login`` and ``callback`` are opened by the browser as pages, so they answer
with redirects, also when something fails. The app opens them too and is led back
with a one-time code, which it exchanges at ``app/session``.
"""

from __future__ import annotations

from typing import Annotated
from urllib.parse import urlencode, urlsplit, urlunsplit

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import RedirectResponse

from story_game.api.config import ApiSettings
from story_game.api.dependencies import (
    ADMIN_ROLE,
    SESSION_COOKIE,
    get_authentication,
    require_own_origin,
    session_credential,
)
from story_game.api.results import unwrap
from story_game.api.schemas.authentication import (
    AppSessionModel,
    AppSessionRequestModel,
    LogoutModel,
    SessionModel,
)
from story_game.application.authentication import (
    AppLoginCompleted,
    AuthenticationErrorKind,
    AuthenticationOperations,
    CompleteLoginRequest,
    EndSessionRequest,
    RedeemLoginHandoverRequest,
    ResolveSessionRequest,
    SessionKind,
    StartLoginRequest,
)
from story_game.application.contracts import Failure

AUTH_PATH = "/api/v1/auth"
CALLBACK_PATH = f"{AUTH_PATH}/callback"
LOGIN_COOKIE = "story_game_login"
APP_LOGIN_COOKIE = "story_game_login_app"
"""Says that the app started the login, also when no valid attempt is left to tell it."""
APP_REDIRECT = "io.github.ukf-hoppmann.storygame://login"
"""Opens the app again; a hyphen, because a URL scheme must not hold an underscore."""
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
    request: Request,
    authentication: Authentication,
    return_to: str = "/",
    app_challenge: Annotated[str | None, Query(pattern=r"^[A-Za-z0-9_-]{43}$")] = None,
) -> RedirectResponse:
    settings = _settings(request)
    result = authentication.start_login.apply(StartLoginRequest(return_to, app_challenge))
    if isinstance(result, Failure):
        return _login_failed(settings, app=app_challenge is not None)
    response = _redirect(result.data.login_url, status.HTTP_302_FOUND)
    _set_login_cookie(response, settings, LOGIN_COOKIE, result.data.state)
    if app_challenge is not None:
        _set_login_cookie(response, settings, APP_LOGIN_COOKIE, "1")
    elif APP_LOGIN_COOKIE in request.cookies:
        response.delete_cookie(APP_LOGIN_COOKIE, path=AUTH_PATH)
    return response


@router.get(
    "/auth/callback",
    status_code=status.HTTP_303_SEE_OTHER,
    response_class=RedirectResponse,
    summary="Take the identity provider's answer: session, or code for the app",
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
        return _login_failed(settings, app=APP_LOGIN_COOKIE in request.cookies)
    completed = result.data
    if isinstance(completed, AppLoginCompleted):
        response = _redirect(
            f"{APP_REDIRECT}?{urlencode({'code': completed.code})}", status.HTTP_303_SEE_OTHER
        )
    else:
        response = _redirect(
            f"{settings.frontend_url}{_with_login_mark(completed.return_to)}",
            status.HTTP_303_SEE_OTHER,
        )
        response.set_cookie(
            SESSION_COOKIE,
            completed.session_id,
            max_age=settings.session_max_hours * 3600,
            path="/",
            secure=_is_https(settings),
            httponly=True,
            samesite="lax",
        )
    _delete_login_cookies(request, response)
    return response


@router.post("/auth/app/session", summary="Exchange the app's one-time code for a session")
def app_session(
    body: AppSessionRequestModel, response: Response, authentication: Authentication
) -> AppSessionModel:
    response.headers["Cache-Control"] = "no-store"
    started = unwrap(
        authentication.redeem_handover.apply(
            RedeemLoginHandoverRequest(body.code, body.verifier)
        )
    )
    return AppSessionModel(session_token=started.session_token)


@router.post("/auth/logout", summary="End the session")
def logout(
    request: Request,
    response: Response,
    authentication: Authentication,
    _own_origin: Annotated[None, Depends(require_own_origin)],
) -> LogoutModel:
    session_id, kind = session_credential(request)
    ended = unwrap(authentication.end_session.apply(EndSessionRequest(session_id, kind)))
    if kind is SessionKind.BROWSER:
        response.delete_cookie(SESSION_COOKIE, path="/")
    return LogoutModel(logout_url=ended.logout_url or f"{_settings(request).frontend_url}/")


@router.get("/session", summary="Who is signed in; also answers when nobody is")
def session(request: Request, response: Response, authentication: Authentication) -> SessionModel:
    response.headers["Cache-Control"] = "no-store"
    result = authentication.resolve_session.apply(
        ResolveSessionRequest(*session_credential(request))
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


def _set_login_cookie(
    response: Response, settings: ApiSettings, name: str, value: str
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=_LOGIN_COOKIE_SECONDS,
        path=AUTH_PATH,
        secure=_is_https(settings),
        httponly=True,
        samesite="lax",
    )


def _delete_login_cookies(request: Request, response: Response) -> None:
    response.delete_cookie(LOGIN_COOKIE, path=AUTH_PATH)
    if APP_LOGIN_COOKIE in request.cookies:
        response.delete_cookie(APP_LOGIN_COOKIE, path=AUTH_PATH)


def _login_failed(settings: ApiSettings, *, app: bool) -> RedirectResponse:
    """The reason is in the log; the page or the app only learns that it did not work."""
    target = f"{APP_REDIRECT}?error=1" if app else f"{settings.frontend_url}/?login_error=1"
    response = _redirect(target, status.HTTP_303_SEE_OTHER)
    response.delete_cookie(LOGIN_COOKIE, path=AUTH_PATH)
    if app:
        response.delete_cookie(APP_LOGIN_COOKIE, path=AUTH_PATH)
    return response
