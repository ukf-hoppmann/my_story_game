"""Accept a scene-image request: authorize, pick the turn window, store it pending."""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import datetime, timedelta

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state import LoadGame, LoadGameRequest
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.llm import SummarizedTurn
from story_game.domain import GameState, StableId

from .errors import SceneImageError, SceneImageErrorKind
from .models import (
    NewSceneImage,
    RequestSceneImageRequest,
    SceneImageDefaults,
    SceneImageJob,
    SceneImageRequested,
)
from .ports import SceneImageStoreError, SceneImageWriter
from .resolve_image_plan import ResolveImageGenerationPlan, ResolveImageGenerationPlanRequest
from .select_scene_image_world import SelectSceneImageWorld, SelectSceneImageWorldRequest

_MAX_SEED = 2**31 - 1


class RequestSceneImage:
    """Decide what one image is generated from and record it as pending.

    Idempotency is explicit: while an image of the same turn is still pending
    (and not older than ``active_window``, so a crashed server cannot block a
    turn forever), a repeated request returns that image and no new job.
    Nothing here calls a model or the image provider.
    """

    def __init__(
        self,
        load_game: LoadGame,
        writer: SceneImageWriter,
        resolve_plan: ResolveImageGenerationPlan,
        defaults: SceneImageDefaults,
        new_id: Callable[[], StableId],
        now: Callable[[], datetime],
        active_window: timedelta,
        new_seed: Callable[[], int] = lambda: random.randint(0, _MAX_SEED),
        world_selection: SelectSceneImageWorld = SelectSceneImageWorld(),
    ) -> None:
        self._load_game = load_game
        self._writer = writer
        self._resolve_plan = resolve_plan
        self._defaults = defaults
        self._new_id = new_id
        self._now = now
        self._active_window = active_window
        self._new_seed = new_seed
        self._world_selection = world_selection

    def apply(
        self, request: RequestSceneImageRequest
    ) -> OperationResult[SceneImageRequested, GameStateOperationError | SceneImageError]:
        loaded = self._load_game.apply(
            LoadGameRequest(
                request.run_id, request.initiator.issuer, request.initiator.subject
            )
        )
        if isinstance(loaded, Failure):
            return loaded
        window = _turn_window(loaded.data.state, self._defaults.turn_window)
        if window is None:
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.NO_STORY,
                    "Es gibt noch keine Erzählung, aus der ein Bild entstehen könnte.",
                )
            )
        sequence, turns = window
        plan = self._resolve_plan.apply(ResolveImageGenerationPlanRequest(self._new_seed()))
        if isinstance(plan, Failure):
            return plan
        world = self._world_selection.apply(
            SelectSceneImageWorldRequest(loaded.data.state.world, turns)
        )
        if isinstance(world, Failure):
            return world
        now = self._now()
        try:
            active = self._writer.find_active(
                request.run_id, sequence, created_after=now - self._active_window
            )
            if active is not None:
                return Success(SceneImageRequested(active, None))
            record = self._writer.create_pending(
                NewSceneImage(
                    self._new_id(), request.run_id, sequence, plan.data, now
                )
            )
        except SceneImageStoreError:
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.STORE_UNAVAILABLE,
                    "Das Szenenbild konnte nicht gespeichert werden.",
                )
            )
        return Success(
            SceneImageRequested(
                record,
                SceneImageJob(record, turns, loaded.data.state.configuration, world.data),
            )
        )


def _turn_window(
    state: GameState, size: int
) -> tuple[int, tuple[SummarizedTurn, ...]] | None:
    story = state.story
    if story.turns:
        window = story.turns[-size:]
        return story.current_turn_sequence, tuple(
            SummarizedTurn(turn.player_input, turn.narration) for turn in window
        )
    if story.initialization is not None:
        opening = story.initialization
        return 0, (SummarizedTurn(opening.prompt, opening.narration),)
    return None


__all__ = ["RequestSceneImage"]
