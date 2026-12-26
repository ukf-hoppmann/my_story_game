"""Whether the caller of a scene-image read or archive belongs to the run."""

from __future__ import annotations

from story_game.application.contracts import Failure
from story_game.application.game_state.errors import RunAccessDenied, RunNotFound
from story_game.application.game_state.membership import load_member_run
from story_game.application.ports import GameRunReader
from story_game.application.run_initiator import RunInitiator
from story_game.domain import StableId

from .ports import SceneImageStoreError


def is_run_member(runs: GameRunReader, run_id: StableId, initiator: RunInitiator) -> bool:
    """``False`` for an unknown run as for a non-member: an operation answers both
    like a run without the image, so nothing about a foreign run is observable.

    A run that cannot be read raises ``SceneImageStoreError``.
    """
    member = load_member_run(runs, run_id, initiator.issuer, initiator.subject)
    if not isinstance(member, Failure):
        return True
    if isinstance(member.error, (RunAccessDenied, RunNotFound)):
        return False
    raise SceneImageStoreError(member.error.detail)
