"""Environment-backed settings for the HTTP adapter."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from importlib.metadata import PackageNotFoundError, version as _package_version

PACKAGE_NAME = "story-game"

_RENAMED_VARIABLES = {
    "STORY_GAME_KEYCLOAK_ISSUER": "STORY_GAME_AUTH_ISSUER",
    "STORY_GAME_KEYCLOAK_JWKS_URI": "STORY_GAME_AUTH_INTERNAL_URL",
    "STORY_GAME_KEYCLOAK_AUDIENCE": "STORY_GAME_AUTH_CLIENT_ID",
}


def installed_version() -> str:
    """Version of the installed backend package, fixed when the image was built.

    Not read from any file at run time: a running process keeps the version it
    was installed with, so a stale backend shows its old number.
    """
    try:
        return _package_version(PACKAGE_NAME)
    except PackageNotFoundError:
        return "unbekannt"


@dataclass(frozen=True, slots=True)
class ApiSettings:
    title: str = "Story Game API"
    version: str = installed_version()
    postgres_dsn: str = (
        "postgresql://story_game:story_game_dev@localhost:5433/story_game"
    )
    prompt_root: str = "prompts"
    auto_migrate: bool = True
    config_path: str = "configs/app.toml"
    llm_config_path: str = "configs/llm.toml"
    dev_issuer: str = "https://dev.story-game.local/realm"
    """Identity used only by tests that override ``get_current_initiator``.

    Production requests are never resolved this way — see
    ``get_current_initiator`` in ``dependencies.py``, which looks up the
    caller's session instead.
    """
    dev_subject: str = "dev-user"
    cors_allowed_origins: tuple[str, ...] = ("http://localhost:5173",)
    """Browser origins allowed to call this API — the Vite dev server by default."""
    auth_provider: str = "keycloak"
    """Which provider profile of ``infrastructure/auth`` is used."""
    auth_issuer: str = "http://localhost:8082/realms/story-game"
    """The trusted issuer, as the browser reaches it; must equal the ``iss`` claim exactly.

    Runs belong to an identity made of issuer and subject: another value
    separates every user from their runs.
    """
    auth_internal_url: str | None = None
    """The issuer's address for calls of this server, if it differs from ``auth_issuer``.

    Needed in Docker: the browser and the backend reach the provider through
    different addresses.
    """
    auth_client_id: str = "story-game-backend"
    auth_client_secret: str | None = field(default=None, repr=False)
    """Required to start the real application."""
    public_url: str = "http://localhost:8000"
    """This server's address in the browser; the provider sends the login back to it."""
    frontend_url: str = "http://localhost:5173"
    """Where the browser goes after login and logout."""
    session_idle_minutes: int = 12 * 60
    session_max_hours: int = 7 * 24
    app_session_idle_days: int = 90
    """A session of the app has no maximum age; it ends after this time without use."""

    @classmethod
    def from_environment(cls) -> ApiSettings:
        _reject_renamed_variables()
        defaults = cls()
        return cls(
            title=os.environ.get("STORY_GAME_API_TITLE", defaults.title),
            version=os.environ.get("STORY_GAME_API_VERSION", defaults.version),
            postgres_dsn=os.environ.get(
                "STORY_GAME_POSTGRES_DSN", defaults.postgres_dsn
            ),
            prompt_root=os.environ.get("STORY_GAME_PROMPT_ROOT", defaults.prompt_root),
            auto_migrate=_boolean_environment(
                "STORY_GAME_AUTO_MIGRATE", default=defaults.auto_migrate
            ),
            config_path=os.environ.get("STORY_GAME_CONFIG_PATH", defaults.config_path),
            llm_config_path=os.environ.get(
                "STORY_GAME_LLM_CONFIG_PATH", defaults.llm_config_path
            ),
            dev_issuer=os.environ.get("STORY_GAME_DEV_ISSUER", defaults.dev_issuer),
            dev_subject=os.environ.get("STORY_GAME_DEV_SUBJECT", defaults.dev_subject),
            cors_allowed_origins=_origin_list_environment(
                "STORY_GAME_CORS_ALLOWED_ORIGINS", default=defaults.cors_allowed_origins
            ),
            auth_provider=os.environ.get("STORY_GAME_AUTH_PROVIDER", defaults.auth_provider),
            auth_issuer=os.environ.get("STORY_GAME_AUTH_ISSUER", defaults.auth_issuer),
            auth_internal_url=os.environ.get("STORY_GAME_AUTH_INTERNAL_URL") or None,
            auth_client_id=os.environ.get("STORY_GAME_AUTH_CLIENT_ID", defaults.auth_client_id),
            auth_client_secret=os.environ.get("STORY_GAME_AUTH_CLIENT_SECRET") or None,
            public_url=os.environ.get("STORY_GAME_PUBLIC_URL", defaults.public_url).rstrip("/"),
            frontend_url=os.environ.get(
                "STORY_GAME_FRONTEND_URL", defaults.frontend_url
            ).rstrip("/"),
            session_idle_minutes=_positive_integer_environment(
                "STORY_GAME_SESSION_IDLE_MINUTES", default=defaults.session_idle_minutes
            ),
            session_max_hours=_positive_integer_environment(
                "STORY_GAME_SESSION_MAX_HOURS", default=defaults.session_max_hours
            ),
            app_session_idle_days=_positive_integer_environment(
                "STORY_GAME_APP_SESSION_IDLE_DAYS", default=defaults.app_session_idle_days
            ),
        )


def _reject_renamed_variables() -> None:
    """An ignored old variable would only show up as logins that fail for no visible reason."""
    found = [
        f"{old} (jetzt {new})" for old, new in _RENAMED_VARIABLES.items() if old in os.environ
    ]
    if found:
        raise RuntimeError(
            "Diese Umgebungsvariablen gibt es nicht mehr: "
            f"{', '.join(found)}. Siehe docs/techdocs/configuration.md."
        )


def _positive_integer_environment(name: str, *, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    if not value.strip().isdecimal() or int(value) == 0:
        raise RuntimeError(f"{name} muss eine ganze Zahl größer als 0 sein")
    return int(value)


def _boolean_environment(name: str, *, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _origin_list_environment(name: str, *, default: tuple[str, ...]) -> tuple[str, ...]:
    value = os.environ.get(name)
    if value is None:
        return default
    origins = tuple(origin.strip() for origin in value.split(",") if origin.strip())
    return origins or default
