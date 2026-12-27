"""Transport shapes for the run-lifecycle endpoints (list, init, play)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints

from story_game.application.initialization_models import (
    MAIN_QUEST_DESCRIPTION_MAX_LENGTH,
    MAIN_QUEST_STAGE_TEXT_MAX_LENGTH,
    MAIN_QUEST_TITLE_MAX_LENGTH,
)
from story_game.domain import CHARACTER_NAME_MAX_LENGTH, GameRole, GameRunStatus

from story_game.api.default_configuration import DEFAULT_GAME_CONFIGURATION

from .common import (
    CHARACTER_ALIASES_MAX,
    CHARACTER_DESCRIPTION_MAX_LENGTH,
    APIModel,
    CharacterProfileModel,
    ControllableCharacterSeedModel,
    EditablePromptProfileModel,
    PlayerInputSummaryModel,
)
from .state import GameStateModel, WorldStateModel

_CharacterName = Annotated[str, Field(max_length=CHARACTER_NAME_MAX_LENGTH)]


def _default_editable_prompt_profile() -> EditablePromptProfileModel:
    """Mirror ``DEFAULT_GAME_CONFIGURATION`` so omitting the field is a no-op."""
    profile = DEFAULT_GAME_CONFIGURATION.prompt_profile
    return EditablePromptProfileModel(
        genre=profile.genre,
        tone=profile.tone,
        prose_style=profile.prose_style,
        perspective=profile.perspective,
        pacing=profile.pacing,
        length=profile.length,
        player_agency=profile.player_agency,
        consequence=profile.consequence,
        challenge=profile.challenge,
        content_profile=profile.content_profile,
    )


class ProposeRunRequestModel(APIModel):
    """What a caller supplies to generate one reviewable, unsaved proposal.

    ``language``/``prompt_profile`` default to the server's previous fixed
    values (see ``api/default_configuration.py``) so existing callers that
    omit them keep today's behavior. ``narrative_boundaries`` and the
    prompt-package reference are not caller-editable and always come from
    that same default. No ``run_name`` either — that is only needed once
    the caller confirms the proposal (``ConfirmRunProposalRequestModel``).
    """

    initial_prompt: str = Field(min_length=1)
    control_mode: Literal["player", "director"]
    controllable_characters: list[ControllableCharacterSeedModel] = Field(
        default_factory=list
    )
    language: str = Field(
        default_factory=lambda: DEFAULT_GAME_CONFIGURATION.language, min_length=1
    )
    prompt_profile: EditablePromptProfileModel = Field(
        default_factory=_default_editable_prompt_profile
    )
    quests_enabled: bool = True


class ContinuationModel(APIModel):
    """One piece of narration plus the player's suggested next moves.

    Bundles narration prose with its ``options`` so a client always finds
    them together, regardless of where the prose is otherwise nested
    (``TurnResultModel.state``) or would have lived on its own
    (``RunProposalModel``). ``options`` is transient, non-canonical
    presentation data — never persisted as part of ``GameState`` or a
    ``StoryTurn``.
    """

    narration: str = Field(min_length=1)
    options: list[str] = Field(default_factory=list)


class MainQuestStageModel(APIModel):
    """One stage of a quest: what has to be achieved, and how often."""

    text: str = Field(min_length=1)
    target: int = Field(ge=1)


class MainQuestModel(APIModel):
    """A proposed main quest, of the opening or for a running game."""

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    stages: list[MainQuestStageModel] = Field(min_length=1)


class MainQuestStageEditModel(APIModel):
    """Checked by the confirmation, which names what is wrong."""

    text: str = Field(max_length=MAIN_QUEST_STAGE_TEXT_MAX_LENGTH)
    target: int


class MainQuestEditModel(APIModel):
    """The caller's new texts; a missing or ``null`` one keeps the proposed text.
    A blank text is rejected by the confirmation."""

    title: str | None = Field(default=None, max_length=MAIN_QUEST_TITLE_MAX_LENGTH)
    description: str | None = Field(
        default=None, max_length=MAIN_QUEST_DESCRIPTION_MAX_LENGTH
    )
    stages: list[MainQuestStageEditModel] | None = None
    """A complete list; missing or ``null`` keeps the proposed stages."""


class RunProposalModel(APIModel):
    """A not-yet-persisted proposal for the caller to review and edit.

    ``world`` lists every extracted character/item/location as a neutral
    entity — nobody is player-controlled yet. ``suggested_player_entity_ids``
    is a display hint only (which switches to default to "Spieler"), not a
    decision; the caller's actual choice is submitted via
    ``ConfirmRunProposalRequestModel``.
    """

    proposal_id: UUID
    continuation: ContinuationModel
    world: WorldStateModel
    suggested_player_entity_ids: list[UUID] = Field(default_factory=list)
    suggested_title: str = Field(min_length=1)
    main_quest: MainQuestModel | None = None


class CharacterDecisionModel(APIModel):
    """``description`` and ``profile`` are complete new texts; a missing or
    ``null`` one keeps what the proposal says."""

    entity_id: UUID
    role: Literal["player", "npc"]
    removed: bool = False
    description: str | None = Field(
        default=None, max_length=CHARACTER_DESCRIPTION_MAX_LENGTH
    )
    profile: CharacterProfileModel | None = None


class ItemDecisionModel(APIModel):
    entity_id: UUID
    removed: bool = False


class ConfirmRunProposalRequestModel(APIModel):
    """What a caller submits to persist a previously generated proposal.

    ``run_name`` is optional: a blank or omitted value falls back to the
    proposal's model-suggested title (see ``RunProposalModel.suggested_title``).
    """

    proposal_id: UUID
    run_name: str | None = None
    character_decisions: list[CharacterDecisionModel] = Field(default_factory=list)
    item_decisions: list[ItemDecisionModel] = Field(default_factory=list)
    main_quest: MainQuestEditModel | None = None


class PlayTurnRequestModel(APIModel):
    """Body of ``POST …/turns``; the field is required, ``null`` lets the story
    continue without an input."""

    player_input: str | None = Field(..., min_length=1)


class ReplayInputRequestModel(APIModel):
    """Body of ``POST …/inputs/{input_id}/replay``; ``null`` or a missing text
    (or one equal to the stored text after trimming) re-narrates it unchanged."""

    player_input: str | None = None


class SubmittedTurnModel(APIModel):
    """Answer of ``POST …/turns``: the stored input, now ``pending``."""

    input_id: UUID
    status: Literal["pending"] = "pending"


class UpdateConfigurationRequestModel(APIModel):
    """Replace a run's editable story-profile categories as a new revision.

    Carries the complete editable profile, not a partial patch — matching
    the underlying ``UpdateGameConfiguration`` operation, which always
    writes a full ``GameConfiguration``. ``control_mode``,
    ``narrative_boundaries`` and the prompt-package reference are not part
    of this request; the server preserves the run's current values for
    those (see ``routers/runs.py::update_configuration``).
    """

    base_revision: int = Field(ge=1)
    language: str = Field(min_length=1)
    prompt_profile: EditablePromptProfileModel
    quests_enabled: bool | None = None
    """Missing or ``null`` keeps the run's value."""


class GoalActionRequestModel(APIModel):
    """An action on one goal, guarded by the revision the user saw."""

    base_revision: int = Field(ge=1)


_QuestTitle = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=MAIN_QUEST_TITLE_MAX_LENGTH
    ),
]
_QuestDescription = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=MAIN_QUEST_DESCRIPTION_MAX_LENGTH,
    ),
]
REJECTED_TITLES_MAX = 10


class ProposeMainQuestRequestModel(APIModel):
    """Ask for a new main quest; ``rejected_titles`` are not to come again."""

    base_revision: int = Field(ge=1)
    rejected_titles: list[_QuestTitle] = Field(
        default_factory=list, max_length=REJECTED_TITLES_MAX
    )


class StartMainQuestRequestModel(APIModel):
    """Start a main quest with the texts the user settled on."""

    base_revision: int = Field(ge=1)
    title: _QuestTitle
    description: _QuestDescription
    stages: list[MainQuestStageEditModel] = Field(default_factory=list)
    """A complete list, checked by the operation."""


class GoalStageEditModel(APIModel):
    """One stage as the user wants it; checked by the operation."""

    text: str = Field(max_length=MAIN_QUEST_STAGE_TEXT_MAX_LENGTH)
    target: int
    keeps: int | None = None
    """Position of the former stage whose entries stay."""


class GoalStagesRequestModel(GoalActionRequestModel):
    stages: list[GoalStageEditModel]


class CountedEntryModel(APIModel):
    """Something „Noch mal prüfen“ counted; ``stage`` is a position from 0."""

    stage: int = Field(ge=0)
    name: str
    turn: int = Field(ge=1)
    quote: str


class GoalCheckResultModel(APIModel):
    """What „Noch mal prüfen“ found; ``game_state`` is new only when something
    was counted or the quest ended."""

    outcome: Literal["open", "completed", "failed"]
    quote: str | None
    counted: list[CountedEntryModel]
    game_state: GameStateModel


class EditCharacterRequestModel(APIModel):
    """The complete new description and profile of a character, not a patch.

    A missing ``name`` or ``aliases`` keeps what the character has; ``aliases``
    replaces all of them, and a former name stays only when it is listed.
    """

    base_revision: int = Field(ge=1)
    name: _CharacterName | None = None
    aliases: list[_CharacterName] | None = Field(
        default=None, max_length=CHARACTER_ALIASES_MAX
    )
    description: str = Field(default="", max_length=CHARACTER_DESCRIPTION_MAX_LENGTH)
    profile: CharacterProfileModel = Field(default_factory=CharacterProfileModel)


class RunSummaryModel(APIModel):
    id: UUID
    name: str = Field(min_length=1)
    status: GameRunStatus
    current_revision: int = Field(ge=1)
    game_role: GameRole
    updated_at: datetime


class RunSummaryListModel(APIModel):
    runs: list[RunSummaryModel] = Field(default_factory=list)


class TurnResultModel(APIModel):
    """The committed state plus transient, non-persisted turn diagnostics.

    ``proposed_change_count``/``summary_failed`` deliberately summarize the
    model's untrusted proposal rather than exposing every
    ``ProposedChange`` operation as its own typed schema variant — this data
    is diagnostic ("what did the model want and why"), not something a UI
    needs to act on structurally today, since the canonical result is
    already fully present in ``state``.
    """

    state: GameStateModel
    continuation: ContinuationModel
    proposed_change_count: int = Field(ge=0)
    summary_failed: bool
    summary_failure_message: str | None = None


class PlayerInputModel(PlayerInputSummaryModel):
    """One stored input; ``result`` is set only when ``status`` is ``done``."""

    result: TurnResultModel | None = None
