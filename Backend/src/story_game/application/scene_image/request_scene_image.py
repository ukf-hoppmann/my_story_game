"""Accept a scene-image request: authorize, pick the turn window, store it pending."""

from __future__ import annotations

import random
from collections.abc import Callable
from datetime import datetime, timedelta

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.game_state import LoadGame, LoadGameRequest
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.llm import SummarizedTurn
from story_game.domain import GameState, StableId, StateRevision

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
from .select_scene_image_world import (
    SelectSceneImageWorld,
    SelectSceneImageWorldRequest,
    build_select_scene_image_world,
)

_MAX_SEED = 2**31 - 1


def _random_seed() -> int:
    return random.randint(0, _MAX_SEED)


def build_request_scene_image(
    load_game: LoadGame,
    writer: SceneImageWriter,
    resolve_plan: ResolveImageGenerationPlan,
    defaults: SceneImageDefaults,
    new_id: Callable[[], StableId],
    now: Callable[[], datetime],
    active_window: timedelta,
    new_seed: Callable[[], int] = _random_seed,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    *,
    world_selection: SelectSceneImageWorld = build_select_scene_image_world(),
) -> RequestSceneImage:
    """Wire the request with the default world selection."""
    return RequestSceneImage(
        load_game,
        writer,
        resolve_plan,
        defaults,
        new_id,
        now,
        active_window,
        new_seed,
        diagnostics,
        world_selection=world_selection,
    )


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
        new_seed: Callable[[], int] = _random_seed,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
        *,
        world_selection: SelectSceneImageWorld,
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
        self._diagnostics = diagnostics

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
        state = loaded.data.state
        # The run name is user-written text: content channel only.
        self._diagnostics.content(
            "game_run.name", run_id=str(request.run_id), name=loaded.data.run.name
        )
        if request.turn_sequence is not None and not 0 <= request.turn_sequence <= (
            state.story.current_turn_sequence
        ):
            return _turn_not_found()
        window = _turn_window(state, self._defaults.turn_window, request.turn_sequence)
        if window is None:
            if request.turn_sequence is not None:
                return _turn_not_found()
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.NO_STORY,
                    "Es gibt noch keine Erzählung, aus der ein Bild entstehen könnte.",
                )
            )
        sequence, turns = window
        world_state = loaded.data.state.world
        revision = _world_revision(state, sequence)
        if revision is not None:
            past = self._load_game.apply(
                LoadGameRequest(
                    request.run_id,
                    request.initiator.issuer,
                    request.initiator.subject,
                    revision,
                )
            )
            if isinstance(past, Failure):
                return past
            world_state = past.data.state.world
        plan = self._resolve_plan.apply(ResolveImageGenerationPlanRequest(self._new_seed()))
        if isinstance(plan, Failure):
            return plan
        world = self._world_selection.apply(
            SelectSceneImageWorldRequest(world_state, turns)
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
    state: GameState, size: int, until: int | None = None
) -> tuple[int, tuple[SummarizedTurn, ...]] | None:
    """The window ending at turn ``until`` (``None``: the latest turn).

    Sequence 0 is the opening; it exists only if the story stored one.
    """
    story = state.story
    end = story.current_turn_sequence if until is None else until
    if end >= 1:
        window = story.turns[max(0, end - size) : end]
        return end, tuple(
            SummarizedTurn(turn.player_input, turn.narration) for turn in window
        )
    if story.initialization is not None:
        opening = story.initialization
        return 0, (SummarizedTurn(opening.prompt, opening.narration),)
    return None


def _world_revision(state: GameState, sequence: int) -> StateRevision | None:
    """The revision whose world the image shows, or ``None`` for the loaded one.

    Turn ``n`` resulted in a revision; the opening is the state its first turn
    was based on. The latest turn is the head, which is already loaded.
    """
    turns = state.story.turns
    if sequence >= state.story.current_turn_sequence:
        return None
    if sequence == 0:
        return turns[0].based_on_revision
    return turns[sequence - 1].resulting_revision


def _turn_not_found() -> Failure[SceneImageError]:
    return Failure(
        SceneImageError(SceneImageErrorKind.NOT_FOUND, "Dieser Zug existiert nicht.")
    )


__all__ = ["RequestSceneImage", "build_request_scene_image"]
