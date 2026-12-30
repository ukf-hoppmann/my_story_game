"""Draft one main quest: a second attempt and texts within the limits."""

from __future__ import annotations

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.initialization_models import (
    MAIN_QUEST_DESCRIPTION_MAX_LENGTH,
    MAIN_QUEST_STAGE_TEXT_MAX_LENGTH,
    MAIN_QUEST_TITLE_MAX_LENGTH,
    ProposedMainQuest,
    ProposedStage,
)
from story_game.application.main_quest.clip_text import clip_at_word
from story_game.application.main_quest.derive_main_quest import (
    DeriveMainQuest,
    DeriveMainQuestRequest,
)
from story_game.application.story_turn_errors import StoryTurnError


class DraftMainQuest:
    """Ask for a main quest, at game start and during the game; nothing is written.

    A failed call is tried a second time, and the texts are cut to the limits.
    """

    def __init__(self, derive: DeriveMainQuest) -> None:
        self._derive = derive

    def apply(
        self, request: DeriveMainQuestRequest
    ) -> OperationResult[ProposedMainQuest, StoryTurnError]:
        derived = self._derive.apply(request)
        if isinstance(derived, Failure):
            derived = self._derive.apply(request)
        if isinstance(derived, Failure):
            return derived
        return Success(
            ProposedMainQuest(
                clip_at_word(derived.data.title, MAIN_QUEST_TITLE_MAX_LENGTH),
                clip_at_word(
                    derived.data.description, MAIN_QUEST_DESCRIPTION_MAX_LENGTH
                ),
                tuple(
                    ProposedStage(
                        clip_at_word(stage.text, MAIN_QUEST_STAGE_TEXT_MAX_LENGTH),
                        stage.target,
                    )
                    for stage in derived.data.stages
                ),
            )
        )


__all__ = ["DraftMainQuest"]
