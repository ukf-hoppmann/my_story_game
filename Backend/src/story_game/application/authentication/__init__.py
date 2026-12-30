"""Login through an external identity provider and the session kept by the server.

The browser only holds a random session id. Which provider is used, and how its
answers look, is known to the infrastructure alone.
"""

from .errors import AuthenticationError, AuthenticationErrorKind
from .login import (
    CompleteLogin,
    CompleteLoginRequest,
    LoginCompleted,
    LoginStarted,
    StartLogin,
    StartLoginRequest,
)
from .models import LoginAttempt, LoginSession, ProvenLogin, SessionLifetime, VerifiedCaller
from .operations import AuthenticationOperations
from .ports import (
    AuthenticationStoreError,
    IdentityProvider,
    IdentityProviderUnavailableError,
    LoginAttemptStore,
    LoginRejectedError,
    SessionStore,
)
from .session import (
    EndSession,
    EndSessionRequest,
    ResolveSession,
    ResolveSessionRequest,
    SessionEnded,
)

__all__ = [
    "AuthenticationError",
    "AuthenticationErrorKind",
    "AuthenticationOperations",
    "AuthenticationStoreError",
    "CompleteLogin",
    "CompleteLoginRequest",
    "EndSession",
    "EndSessionRequest",
    "IdentityProvider",
    "IdentityProviderUnavailableError",
    "LoginAttempt",
    "LoginAttemptStore",
    "LoginCompleted",
    "LoginRejectedError",
    "LoginSession",
    "LoginStarted",
    "ProvenLogin",
    "ResolveSession",
    "ResolveSessionRequest",
    "SessionEnded",
    "SessionLifetime",
    "SessionStore",
    "StartLogin",
    "StartLoginRequest",
    "VerifiedCaller",
]
