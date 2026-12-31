"""What differs between identity providers that speak OpenID Connect.

Everything that is the same for all of them, above all checking a token, is
in ``oidc_provider.py``. A new provider needs one more profile here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

Claims = Mapping[str, object]


@dataclass(frozen=True, slots=True)
class OidcProviderProfile:
    """Paths are relative to the issuer; the readers take the claims of a checked ID token."""

    provider_id: str
    login_path: str
    token_path: str
    keys_path: str
    logout_path: str
    read_roles: Callable[[Claims], frozenset[str]]
    read_username: Callable[[Claims], str | None]


def _keycloak_roles(claims: Claims) -> frozenset[str]:
    """Realm roles are under ``realm_access.roles``; anything else is no role."""
    realm_access = claims.get("realm_access")
    if not isinstance(realm_access, Mapping):
        return frozenset()
    roles = realm_access.get("roles")
    if not isinstance(roles, list):
        return frozenset()
    return frozenset(role for role in roles if isinstance(role, str))


def _preferred_username(claims: Claims) -> str | None:
    username = claims.get("preferred_username")
    return username.strip() or None if isinstance(username, str) else None


_AUTH0_ROLES_CLAIM = "https://story-game/roles"


def _auth0_roles(claims: Claims) -> frozenset[str]:
    """An Action of the tenant puts the roles in this claim; anything else is no role."""
    roles = claims.get(_AUTH0_ROLES_CLAIM)
    if not isinstance(roles, list):
        return frozenset()
    return frozenset(role for role in roles if isinstance(role, str))


def _nickname(claims: Claims) -> str | None:
    username = claims.get("nickname")
    return username.strip() or None if isinstance(username, str) else None


KEYCLOAK = OidcProviderProfile(
    provider_id="keycloak",
    login_path="/protocol/openid-connect/auth",
    token_path="/protocol/openid-connect/token",
    keys_path="/protocol/openid-connect/certs",
    logout_path="/protocol/openid-connect/logout",
    read_roles=_keycloak_roles,
    read_username=_preferred_username,
)

AUTH0 = OidcProviderProfile(
    provider_id="auth0",
    login_path="/authorize",
    token_path="/oauth/token",
    keys_path="/.well-known/jwks.json",
    logout_path="/oidc/logout",
    read_roles=_auth0_roles,
    read_username=_nickname,
)

_PROFILES = {profile.provider_id: profile for profile in (KEYCLOAK, AUTH0)}


def provider_profile(provider_id: str) -> OidcProviderProfile:
    try:
        return _PROFILES[provider_id]
    except KeyError:
        raise ValueError(
            f"Unbekannter Anbieter für die Anmeldung: {provider_id!r}. "
            f"Bekannt: {', '.join(sorted(_PROFILES))}"
        ) from None


__all__ = ["AUTH0", "KEYCLOAK", "Claims", "OidcProviderProfile", "provider_profile"]
