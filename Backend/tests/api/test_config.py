"""Environment variables of login and session."""

from __future__ import annotations

import pytest

from story_game.api.config import ApiSettings


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("STORY_GAME_KEYCLOAK_ISSUER", "STORY_GAME_AUTH_ISSUER"),
        ("STORY_GAME_KEYCLOAK_JWKS_URI", "STORY_GAME_AUTH_INTERNAL_URL"),
        ("STORY_GAME_KEYCLOAK_AUDIENCE", "STORY_GAME_AUTH_CLIENT_ID"),
    ],
)
def test_a_renamed_variable_stops_the_start_and_names_the_new_one(
    monkeypatch: pytest.MonkeyPatch, old: str, new: str
) -> None:
    monkeypatch.setenv(old, "http://somewhere.test")

    with pytest.raises(RuntimeError, match=f"{old}.*{new}"):
        ApiSettings.from_environment()


def test_the_login_settings_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORY_GAME_AUTH_INTERNAL_URL", "")
    monkeypatch.setenv("STORY_GAME_AUTH_CLIENT_SECRET", "very-secret")
    monkeypatch.setenv("STORY_GAME_FRONTEND_URL", "https://game.test/")
    monkeypatch.setenv("STORY_GAME_SESSION_IDLE_MINUTES", "30")

    settings = ApiSettings.from_environment()

    assert settings.auth_internal_url is None
    assert settings.frontend_url == "https://game.test"
    assert (settings.session_idle_minutes, settings.session_max_hours) == (30, 168)
    assert settings.auth_client_secret == "very-secret"
    assert "very-secret" not in repr(settings)


@pytest.mark.parametrize("value", ["0", "-1", "viel", ""])
def test_a_session_length_must_be_a_positive_number(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("STORY_GAME_SESSION_MAX_HOURS", value)

    with pytest.raises(RuntimeError, match="STORY_GAME_SESSION_MAX_HOURS"):
        ApiSettings.from_environment()


def test_the_app_stays_signed_in_ninety_days_unless_set_otherwise(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("STORY_GAME_APP_SESSION_IDLE_DAYS", raising=False)
    assert ApiSettings.from_environment().app_session_idle_days == 90

    monkeypatch.setenv("STORY_GAME_APP_SESSION_IDLE_DAYS", "30")
    assert ApiSettings.from_environment().app_session_idle_days == 30

    monkeypatch.setenv("STORY_GAME_APP_SESSION_IDLE_DAYS", "0")
    with pytest.raises(RuntimeError, match="STORY_GAME_APP_SESSION_IDLE_DAYS"):
        ApiSettings.from_environment()
