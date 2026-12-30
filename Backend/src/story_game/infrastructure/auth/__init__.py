"""Adapters for identity providers."""

from .oidc_provider import OidcClientSettings, OidcIdentityProvider
from .profiles import KEYCLOAK, OidcProviderProfile, provider_profile

__all__ = [
    "KEYCLOAK",
    "OidcClientSettings",
    "OidcIdentityProvider",
    "OidcProviderProfile",
    "provider_profile",
]
