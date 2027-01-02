"""The operations of login and session, wired by the composition root."""

from __future__ import annotations

from dataclasses import dataclass

from .handover import RedeemLoginHandover
from .login import CompleteLogin, StartLogin
from .session import EndSession, ResolveSession


@dataclass(frozen=True, slots=True)
class AuthenticationOperations:
    start_login: StartLogin
    complete_login: CompleteLogin
    redeem_handover: RedeemLoginHandover
    resolve_session: ResolveSession
    end_session: EndSession


__all__ = ["AuthenticationOperations"]
