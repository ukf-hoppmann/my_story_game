"""Login at any provider that speaks OpenID Connect (authorization code with PKCE)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx
import jwt
from jwt import PyJWKClient

from story_game.application.authentication import (
    IdentityProvider,
    IdentityProviderUnavailableError,
    LoginRejectedError,
    ProvenLogin,
    VerifiedCaller,
)
from story_game.application.run_initiator import RunInitiator

from .profiles import OidcProviderProfile

_TIMEOUT_SECONDS = 10.0
_CLOCK_SKEW_SECONDS = 10
_ERROR_CODE = re.compile(r"[a-z_]{1,40}")


@dataclass(frozen=True, slots=True)
class OidcClientSettings:
    issuer: str
    """As the browser reaches it; also the expected ``iss`` claim."""
    internal_url: str | None
    """The issuer's address for calls of this server, if it is another one."""
    client_id: str
    client_secret: str = field(repr=False)
    login_callback_url: str
    after_logout_url: str


class SigningKeys(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> Any: ...


class OidcIdentityProvider(IdentityProvider):
    def __init__(
        self,
        profile: OidcProviderProfile,
        settings: OidcClientSettings,
        http_client: httpx.Client,
        signing_keys: SigningKeys | None = None,
    ) -> None:
        self._profile = profile
        self._settings = settings
        self._http = http_client
        self._internal_url = settings.internal_url or settings.issuer
        self._keys = signing_keys or PyJWKClient(self._internal(profile.keys_path))

    def login_url(
        self, *, state: str, nonce: str, code_verifier: str, ask_credentials: bool = False
    ) -> str:
        # ``prompt`` is standard OpenID Connect, so no provider profile is needed.
        prompt = {"prompt": "login"} if ask_credentials else {}
        return self._for_browser(
            self._profile.login_path,
            **prompt,
            response_type="code",
            client_id=self._settings.client_id,
            redirect_uri=self._settings.login_callback_url,
            scope="openid profile",
            state=state,
            nonce=nonce,
            code_challenge=_challenge(code_verifier),
            code_challenge_method="S256",
        )

    def redeem(self, *, code: str, nonce: str, code_verifier: str) -> ProvenLogin:
        id_token = self._exchange(code, code_verifier)
        claims = self._checked_claims(id_token)
        if not hmac.compare_digest(str(claims.get("nonce", "")).encode(), nonce.encode()):
            raise LoginRejectedError("Das ID-Token gehört nicht zu dieser Anmeldung")
        caller = VerifiedCaller(
            RunInitiator(self._settings.issuer, claims["sub"]),
            self._profile.read_roles(claims),
            self._profile.read_username(claims),
        )
        return ProvenLogin(caller, id_token)

    def logout_url(self, logout_hint: str) -> str:
        return self._for_browser(
            self._profile.logout_path,
            client_id=self._settings.client_id,
            id_token_hint=logout_hint,
            post_logout_redirect_uri=self._settings.after_logout_url,
        )

    def _exchange(self, code: str, code_verifier: str) -> str:
        try:
            response = self._http.post(
                self._internal(self._profile.token_path),
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": self._settings.login_callback_url,
                    "client_id": self._settings.client_id,
                    "client_secret": self._settings.client_secret,
                    "code_verifier": code_verifier,
                },
                timeout=_TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as error:
            raise IdentityProviderUnavailableError(
                f"Der Anbieter ist nicht erreichbar ({type(error).__name__})"
            ) from error
        if response.status_code >= 500:
            raise IdentityProviderUnavailableError(
                f"Der Anbieter antwortet mit HTTP {response.status_code}"
            )
        answer = _json_object(response)
        if response.status_code != 200:
            raise LoginRejectedError(
                f"Der Anbieter lehnt den Code ab: HTTP {response.status_code}{_error_code(answer)}"
            )
        id_token = answer.get("id_token")
        if not isinstance(id_token, str):
            raise LoginRejectedError("Der Anbieter hat kein ID-Token geschickt")
        return id_token

    def _checked_claims(self, id_token: str) -> dict[str, Any]:
        try:
            key = self._keys.get_signing_key_from_jwt(id_token)
            claims = jwt.decode(
                id_token,
                key.key,
                algorithms=["RS256"],
                issuer=self._settings.issuer,
                audience=self._settings.client_id,
                leeway=_CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "iat", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            raise IdentityProviderUnavailableError(
                "Die Schlüssel des Anbieters sind nicht abrufbar"
            ) from error
        except jwt.InvalidIssuerError as error:
            raise LoginRejectedError(
                "Das ID-Token stammt von einem anderen Issuer als STORY_GAME_AUTH_ISSUER"
            ) from error
        except jwt.PyJWTError as error:
            raise LoginRejectedError(
                f"Das ID-Token ist ungültig ({type(error).__name__})"
            ) from error
        if not claims["sub"].strip():
            raise LoginRejectedError("Dem ID-Token fehlt der Nutzer")
        if claims.get("azp", self._settings.client_id) != self._settings.client_id:
            raise LoginRejectedError("Das ID-Token wurde für einen anderen Client ausgestellt")
        return claims

    def _internal(self, path: str) -> str:
        return f"{self._internal_url.rstrip('/')}{path}"

    def _for_browser(self, path: str, **parameters: str) -> str:
        return f"{self._settings.issuer.rstrip('/')}{path}?{urlencode(parameters)}"


def _challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _json_object(response: httpx.Response) -> dict[str, object]:
    try:
        answer = response.json()
    except ValueError:
        return {}
    return answer if isinstance(answer, dict) else {}


def _error_code(answer: dict[str, object]) -> str:
    """Only the standard's short code; a description could hold anything."""
    code = answer.get("error")
    return f", {code}" if isinstance(code, str) and _ERROR_CODE.fullmatch(code) else ""


__all__ = ["OidcClientSettings", "OidcIdentityProvider", "SigningKeys"]
