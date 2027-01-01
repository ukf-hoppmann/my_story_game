"""The shared OpenID Connect adapter, with the profiles of Keycloak, Auth0 and an invented one.

A locally generated key stands in for the provider's signing key and an httpx
mock transport for its token endpoint, so no provider has to run.
"""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from story_game.application.authentication import (
    IdentityProviderUnavailableError,
    LoginRejectedError,
    VerifiedCaller,
)
from story_game.application.run_initiator import RunInitiator
from story_game.infrastructure.auth import (
    AUTH0,
    KEYCLOAK,
    OidcClientSettings,
    OidcIdentityProvider,
    OidcProviderProfile,
    provider_profile,
)

ISSUER = "http://auth.test/realms/game"
AUTH0_ISSUER = "https://tenant.auth0.test/"
AUTH0_ROLES = "https://story-game/roles"
_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)

OTHER = OidcProviderProfile(
    provider_id="other",
    login_path="/authorize",
    token_path="/oauth/token",
    keys_path="/keys.json",
    logout_path="/v2/logout",
    read_roles=lambda claims: frozenset(claims.get("https://game.test/roles", ())),  # type: ignore[call-overload]
    read_username=lambda claims: str(claims["nickname"]),
)


class _Keys:
    def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
        return SimpleNamespace(key=_KEY.public_key())


class _NoKeys:
    def get_signing_key_from_jwt(self, token: str) -> SimpleNamespace:
        raise jwt.PyJWKClientConnectionError("weg")


def _settings(issuer: str = ISSUER, internal_url: str | None = None) -> OidcClientSettings:
    return OidcClientSettings(
        issuer=issuer,
        internal_url=internal_url,
        client_id="game",
        client_secret="client-secret",
        login_callback_url="http://api.test/callback",
        after_logout_url="http://game.test/",
    )


def _id_token(key: object = _KEY, algorithm: str = "RS256", **changes: object) -> str:
    now = datetime.now(UTC)
    claims: dict[str, object] = {
        "iss": ISSUER,
        "aud": "game",
        "sub": "user-1",
        "nonce": "nonce",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        **changes,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm=algorithm)  # type: ignore[arg-type]


def _provider(
    answer: Callable[[httpx.Request], httpx.Response] | str,
    profile: OidcProviderProfile = KEYCLOAK,
    settings: OidcClientSettings | None = None,
    keys: object | None = None,
) -> OidcIdentityProvider:
    def token_answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id_token": answer})

    handler = token_answer if isinstance(answer, str) else answer
    return OidcIdentityProvider(
        profile,
        settings or _settings(),
        httpx.Client(transport=httpx.MockTransport(handler)),
        keys or _Keys(),  # type: ignore[arg-type]
    )


def _redeem(provider: OidcIdentityProvider) -> VerifiedCaller:
    return provider.redeem(code="code", nonce="nonce", code_verifier="verifier").caller


def test_the_login_address_carries_state_nonce_and_the_hashed_verifier() -> None:
    url = _provider("").login_url(state="s", nonce="n", code_verifier="verifier")

    query = {name: values[0] for name, values in parse_qs(urlsplit(url).query).items()}
    digest = base64.urlsafe_b64encode(hashlib.sha256(b"verifier").digest()).decode().rstrip("=")
    assert url.startswith(f"{ISSUER}/protocol/openid-connect/auth?")
    assert query == {
        "response_type": "code",
        "client_id": "game",
        "redirect_uri": "http://api.test/callback",
        "scope": "openid profile",
        "state": "s",
        "nonce": "n",
        "code_challenge": digest,
        "code_challenge_method": "S256",
    }


def test_a_login_at_keycloak_gives_identity_roles_and_name() -> None:
    requests: list[httpx.Request] = []
    token = _id_token(
        realm_access={"roles": ["admin", "offline_access"]}, preferred_username="testadmin"
    )

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id_token": token, "access_token": "unused"})

    settings = _settings(internal_url="http://keycloak:8080/realms/game")
    login = _provider(answer, settings=settings).redeem(
        code="code", nonce="nonce", code_verifier="verifier"
    )

    assert login.caller == VerifiedCaller(
        RunInitiator(ISSUER, "user-1"), frozenset({"admin", "offline_access"}), "testadmin"
    )
    assert login.logout_hint == token
    assert str(requests[0].url) == (
        "http://keycloak:8080/realms/game/protocol/openid-connect/token"
    )
    body = parse_qs(requests[0].content.decode())
    assert body["code"] == ["code"] and body["code_verifier"] == ["verifier"]
    assert body["client_secret"] == ["client-secret"]


def test_another_provider_needs_only_another_profile() -> None:
    issuer = "https://other.test/"
    token = _id_token(iss=issuer, nickname="lena", **{"https://game.test/roles": ["admin"]})
    provider = _provider(token, OTHER, _settings(issuer))

    assert provider.login_url(state="s", nonce="n", code_verifier="v").startswith(
        "https://other.test/authorize?"
    )
    assert _redeem(provider) == VerifiedCaller(
        RunInitiator(issuer, "user-1"), frozenset({"admin"}), "lena"
    )


def _auth0(token: str) -> OidcIdentityProvider:
    return _provider(token, AUTH0, _settings(AUTH0_ISSUER))


def test_a_login_at_auth0_gives_identity_roles_and_name() -> None:
    requests: list[httpx.Request] = []
    token = _id_token(iss=AUTH0_ISSUER, nickname="lena", **{AUTH0_ROLES: ["admin"]})

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id_token": token})

    provider = _provider(answer, AUTH0, _settings(AUTH0_ISSUER))

    assert provider.login_url(state="s", nonce="n", code_verifier="v").startswith(
        "https://tenant.auth0.test/authorize?"
    )
    assert _redeem(provider) == VerifiedCaller(
        RunInitiator(AUTH0_ISSUER, "user-1"), frozenset({"admin"}), "lena"
    )
    assert str(requests[0].url) == "https://tenant.auth0.test/oauth/token"
    assert AUTH0.keys_path == "/.well-known/jwks.json"


def test_the_logout_address_at_auth0() -> None:
    url = _auth0("").logout_url("the-id-token")

    assert url.startswith("https://tenant.auth0.test/oidc/logout?")
    assert parse_qs(urlsplit(url).query) == {
        "client_id": ["game"],
        "id_token_hint": ["the-id-token"],
        "post_logout_redirect_uri": ["http://game.test/"],
    }


@pytest.mark.parametrize("roles", [None, "admin", {"admin": True}, [1, None]])
def test_a_missing_or_malformed_auth0_role_claim_yields_no_roles(roles: object) -> None:
    token = _id_token(iss=AUTH0_ISSUER, **{AUTH0_ROLES: roles})

    assert _redeem(_auth0(token)).roles == frozenset()


@pytest.mark.parametrize("nickname", [None, 7, "  "])
def test_a_missing_or_malformed_auth0_nickname_yields_none(nickname: object) -> None:
    token = _id_token(iss=AUTH0_ISSUER, nickname=nickname)

    assert _redeem(_auth0(token)).username is None


def test_the_logout_address_names_the_login_and_the_way_back() -> None:
    url = _provider("").logout_url("the-id-token")

    assert url.startswith(f"{ISSUER}/protocol/openid-connect/logout?")
    assert parse_qs(urlsplit(url).query) == {
        "client_id": ["game"],
        "id_token_hint": ["the-id-token"],
        "post_logout_redirect_uri": ["http://game.test/"],
    }


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(_id_token(exp=datetime.now(UTC) - timedelta(minutes=1)), id="expired"),
        pytest.param(_id_token(exp=None), id="no expiry"),
        pytest.param(_id_token(iss="http://someone-else.test"), id="issuer"),
        pytest.param(_id_token(aud="another-client"), id="audience"),
        pytest.param(_id_token(aud=["game", "other"], azp="other"), id="authorized party"),
        pytest.param(_id_token(nonce="another"), id="nonce"),
        pytest.param(_id_token(nonce=None), id="no nonce"),
        pytest.param(_id_token(sub=None), id="no subject"),
        pytest.param(_id_token(sub=" "), id="empty subject"),
        pytest.param(_id_token(key=_OTHER_KEY), id="foreign key"),
        pytest.param(_id_token(key="s" * 32, algorithm="HS256"), id="algorithm"),
        pytest.param("not-a-token", id="malformed"),
    ],
)
def test_an_untrustworthy_id_token_is_rejected(token: str) -> None:
    with pytest.raises(LoginRejectedError) as raised:
        _redeem(_provider(token))

    assert token not in str(raised.value)


@pytest.mark.parametrize("realm_access", [None, "admin", {"roles": "admin"}, {"roles": [1, None]}])
def test_a_missing_or_malformed_role_claim_yields_no_roles(realm_access: object) -> None:
    assert _redeem(_provider(_id_token(realm_access=realm_access))).roles == frozenset()


@pytest.mark.parametrize("username", [None, 7, "  "])
def test_a_missing_or_malformed_username_yields_none(username: object) -> None:
    assert _redeem(_provider(_id_token(preferred_username=username))).username is None


def test_a_refused_code_is_rejected_without_repeating_the_description() -> None:
    provider = _provider(
        lambda request: httpx.Response(
            400, json={"error": "invalid_grant", "error_description": "geheim"}
        )
    )

    with pytest.raises(LoginRejectedError, match="HTTP 400, invalid_grant") as raised:
        _redeem(provider)
    assert "geheim" not in str(raised.value)


@pytest.mark.parametrize("answer", [{}, [], {"id_token": 5}])
def test_an_answer_without_an_id_token_is_rejected(answer: object) -> None:
    with pytest.raises(LoginRejectedError):
        _redeem(_provider(lambda request: httpx.Response(200, json=answer)))


def _refuse_connection(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("weg")


@pytest.mark.parametrize("answer", [_refuse_connection, lambda request: httpx.Response(502)])
def test_an_unreachable_provider_is_told_apart(
    answer: Callable[[httpx.Request], httpx.Response],
) -> None:
    with pytest.raises(IdentityProviderUnavailableError):
        _redeem(_provider(answer))


def test_missing_signing_keys_count_as_an_unreachable_provider() -> None:
    with pytest.raises(IdentityProviderUnavailableError):
        _redeem(_provider(_id_token(), keys=_NoKeys()))


def test_the_profile_is_chosen_by_name_and_an_unknown_one_is_refused() -> None:
    assert provider_profile("keycloak") is KEYCLOAK
    assert provider_profile("auth0") is AUTH0
    with pytest.raises(ValueError, match="'fantasia'.*auth0, keycloak"):
        provider_profile("fantasia")


def test_the_secret_does_not_show_up_in_the_settings_text() -> None:
    assert "client-secret" not in repr(_settings())


def test_the_provider_can_be_told_to_ask_for_the_credentials() -> None:
    url = _provider("").login_url(
        state="s", nonce="n", code_verifier="verifier", ask_credentials=True
    )

    assert parse_qs(urlsplit(url).query)["prompt"] == ["login"]
