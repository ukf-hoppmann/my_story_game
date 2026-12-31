"""Adapters for identity providers."""

from .oidc_provider import OidcClientSettings, OidcIdentityProvider
from .profiles import AUTH0, KEYCLOAK, OidcProviderProfile, provider_profile

__all__ = [
    "AUTH0",
    "KEYCLOAK",
    "OidcClientSettings",
    "OidcIdentityProvider",
    "OidcProviderProfile",
    "provider_profile",
]
