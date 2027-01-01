"""Login through an external identity provider and the session kept by the server.

The browser only holds a random session id. Which provider is used, and how its
answers look, is known to the infrastructure alone.
"""

from .errors import AuthenticationError, AuthenticationErrorKind
from .handover import (
    AppSessionStarted,
    RedeemLoginHandover,
    RedeemLoginHandoverRequest,
)
from .login import (
    AppLoginCompleted,
    CompleteLogin,
    CompleteLoginRequest,
    LoginCompleted,
    LoginStarted,
    StartLogin,
    StartLoginRequest,
)
from .models import (
    LoginAttempt,
    LoginHandover,
    LoginSession,
    ProvenLogin,
    SessionKind,
    SessionLifetime,
    VerifiedCaller,
)
from .operations import AuthenticationOperations
from .ports import (
    AuthenticationStoreError,
    IdentityProvider,
    IdentityProviderUnavailableError,
    LoginAttemptStore,
    LoginHandoverStore,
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
    "AppLoginCompleted",
    "AppSessionStarted",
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
    "LoginHandover",
    "LoginHandoverStore",
    "LoginRejectedError",
    "LoginSession",
    "LoginStarted",
    "ProvenLogin",
    "RedeemLoginHandover",
    "RedeemLoginHandoverRequest",
    "ResolveSession",
    "ResolveSessionRequest",
    "SessionEnded",
    "SessionKind",
    "SessionLifetime",
    "SessionStore",
    "StartLogin",
    "StartLoginRequest",
    "VerifiedCaller",
]
