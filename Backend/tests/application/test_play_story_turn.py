from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path


from story_game.application import Failure, Success
from story_game.application.game_state import (
    CommitCompletedTurn,
    LoadGame,
    RunAccessDenied,
    RunConflict,
    RunNotFound,
)
from story_game.application.generate_story import GenerateStory
from story_game.application.main_quest.follow_main_quest import FollowMainQuest
from story_game.application.summarize_story import SummarizeStory
from story_game.application.player_input import NewPlayerInput, PlayerInputFailure
from story_game.application.run_initiator import RunInitiator
from story_game.application.llm import (
    CandidateEntity,
    CandidateLink,
    CandidateSceneReference,
    ExtractionPromptSelectionResolver,
    GenerationConfiguration,
    GenerationOptions,
    LLMError,
    LLMErrorKind,
    ModelSelection,
    StoryGenerationData,
    StoryPromptSelectionResolver,
    StorySummaryText,
    SummaryPromptSelectionResolver,
    TurnChangeCandidate,
    WorldTidyPromptResolver,
    WorldTidyVerdict,
)
from story_game.application.world_tidying.tidy_world import build_tidy_world
from story_game.application.play_story_turn import (
    PlayStoryTurn,
    PlayStoryTurnRequest,
)
from story_game.application.story_turn_context import (
    build_story_turn_context_selection,
)
from story_game.application.story_turn_errors import StoryTurnErrorKind
from story_game.domain import (
    EntityKind,
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    GameState,
    RelationKind,
    StateRevision,
    StorySequence,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w
from tests.application.main_quest_double import check_operation
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.story_summary_double import fixed_interval_policy
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.application.world_tracking_double import FixedWorldTrackingPolicy
from tests.ids import sid
from story_game.application.extract_story_turn_changes import build_extract_story_turn_changes
from story_game.application.world_approval.approve_story_turn_changes import build_approve_story_turn_changes


PROMPT_ROOT = Path(__file__).parents[2] / "prompts"

RUN_ID = sid("run")
INPUT_ID = sid("input")
INITIATOR = RunInitiator("https://identity.example/realms/story", "user-1")
NARRATION = "Maren erhebt sich und tritt hinaus in den Regen."


class FakeStore:
    def __init__(self, state: GameState, run: GameRun) -> None:
        self.state = state
        self.run = run
        self.committed: object | None = None
        self.inputs = InMemoryPlayerInputStore()

    def load_run(self, run_id):
        return self.run

    def load_state(self, run_id, *, revision=None):
        return self.state

    def commit_turn(self, request):
        self.inputs.complete(request)
        self.committed = request
        return self.state.complete_turn(
            request.changes, request.turn, request.new_summary_segment
        )


class FixedConfigurationResolver:
    def resolve(self, task):
        return Success(
            GenerationConfiguration(
                ModelSelection("lmstudio", f"model-{task.value}"),
                GenerationOptions(temperature=0.5),
            )
        )


CONTINUATION_OPTIONS = ("Weitergehen", "Umkehren")


class FakeStoryPort:
    def __init__(self, result=None) -> None:
        self.result = result or Success(StoryGenerationData(NARRATION, CONTINUATION_OPTIONS))
        self.call = None

    def generate(self, call):
        self.call = call
        return self.result


class FakeSummaryPort:
    def __init__(self, result=None) -> None:
        self.result = result or Success(StorySummaryText("Maren hat das Wirtshaus verlassen."))
        self.call = None

    def summarize(self, call):
        self.call = call
        return self.result


class FakeExtractionPort:
    def __init__(self, result=None) -> None:
        self.result = result or Success(TurnChangeCandidate())
        self.call = None

    def extract(self, call):
        self.call = call
        return self.result


class FakeTidyPort:
    def __init__(self, result=None) -> None:
        self.result = result or Success(WorldTidyVerdict())
        self.calls = []

    def find(self, call):
        self.calls.append(call)
        return self.result


def run_with(controlled_entity_ids=(w.MAREN,)) -> GameRun:
    timestamp = datetime(2026, 8, 17, tzinfo=UTC)
    return GameRun(
        RUN_ID,
        "Marens Reise",
        GameRunStatus.ACTIVE,
        StateRevision(1),
        (
            GameRunMember(
                INITIATOR.issuer,
                INITIATOR.subject,
                GameRole.OWNER,
                controlled_entity_ids,
            ),
        ),
        timestamp,
        timestamp,
    )


def workflow(
    story_port=None,
    extraction_port=None,
    summary_port=None,
    store=None,
    run=None,
    summary_interval=1,
    world_tracking=None,
    turn_schedule=None,
    extraction_parts=1,
    player_input="Ich gehe hinaus.",
    approve=None,
    diagnostics=None,
    input_id=INPUT_ID,
    new_ids=None,
    run_id=RUN_ID,
    follow_main_quest=None,
    state=None,
    tidy_port=None,
) -> tuple[PlayStoryTurn, FakeStore]:
    state = state or w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    resolved_store = store or FakeStore(state, run or run_with())
    resolved_store.inputs.create_pending(
        NewPlayerInput(
            input_id, run_id, INITIATOR.issuer, INITIATOR.subject, player_input
        )
    )
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)
    ids = new_ids or iter(f"generated-{number}" for number in range(1, 50))
    operation = PlayStoryTurn(
        LoadGame(resolved_store, resolved_store),
        build_story_turn_context_selection(),
        GenerateStory(
            StoryPromptSelectionResolver(catalog),
            FixedConfigurationResolver(),
            story_port or FakeStoryPort(),
        ),
        build_extract_story_turn_changes(
            ExtractionPromptSelectionResolver(catalog),
            FixedConfigurationResolver(),
            extraction_port or FakeExtractionPort(),
            *([diagnostics] if diagnostics is not None else []),
            parts=extraction_parts,
        ),
        approve or build_approve_story_turn_changes(lambda: sid(next(ids))),
        SummarizeStory(
            SummaryPromptSelectionResolver(catalog),
            FixedConfigurationResolver(),
            summary_port or FakeSummaryPort(),
        ),
        CommitCompletedTurn(resolved_store, resolved_store),
        follow_main_quest=follow_main_quest
        or FollowMainQuest(check_operation()),
        tidy_world=build_tidy_world(
            WorldTidyPromptResolver(catalog),
            FixedConfigurationResolver(),
            tidy_port or FakeTidyPort(),
            *([diagnostics] if diagnostics is not None else []),
        ),
        inputs=resolved_store.inputs,
        summary_policy=fixed_interval_policy(summary_interval),
        world_tracking=world_tracking or FixedWorldTrackingPolicy(True),
        turn_schedule=turn_schedule or FixedTurnSchedulePolicy(),
        new_id=lambda: sid(next(ids)),
        now=lambda: datetime(2026, 8, 17, 12, tzinfo=UTC),
    )
    return operation, resolved_store


def request() -> PlayStoryTurnRequest:
    return PlayStoryTurnRequest(RUN_ID, INITIATOR, INPUT_ID)


def test_a_complete_turn_persists_narration_and_the_next_revision() -> None:
    operation, store = workflow()

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert result.data.state.revision == StateRevision(2)
    assert store.committed is not None
    assert store.committed.turn.narration == NARRATION
    assert store.committed.turn.player_input == "Ich gehe hinaus."
    # The fixture already holds one narrated turn, so this is the second.
    assert store.committed.turn.sequence == StorySequence(2)


def test_a_complete_turn_carries_transient_continuation_options() -> None:
    operation, _ = workflow()

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert result.data.continuation_options == CONTINUATION_OPTIONS


def test_the_continuation_options_are_handed_to_the_commit() -> None:
    operation, store = workflow()

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert store.committed.continuation_options == CONTINUATION_OPTIONS


def test_the_extraction_line_carries_the_revision_the_turn_was_based_on() -> None:
    from tests.application.diagnostics_double import FakeDiagnosticsLog

    diagnostics = FakeDiagnosticsLog()
    operation, _ = workflow(diagnostics=diagnostics)

    result = operation.apply(request())

    assert isinstance(result, Success), result
    (traced,) = [
        fields
        for step, fields in diagnostics.traced
        if step == "extract_story_turn_changes.request"
    ]
    assert traced["base_revision"] == 1


def test_the_turn_start_carries_the_number_of_the_turn_it_produces() -> None:
    from tests.application.diagnostics_double import FakeDiagnosticsLog

    diagnostics = FakeDiagnosticsLog()
    operation, store = workflow(diagnostics=diagnostics)
    operation._diagnostics = diagnostics
    expected = store.state.story.current_turn_sequence + 1

    result = operation.apply(request())

    assert isinstance(result, Success), result
    (started,) = [f for s, f in diagnostics.traced if s == "play_story_turn.start"]
    assert started["turn_number"] == expected
    assert isinstance(started["turn_number"], int)


def test_the_run_name_goes_only_to_the_content_channel_once_per_turn() -> None:
    from tests.application.diagnostics_double import FakeDiagnosticsLog

    diagnostics = FakeDiagnosticsLog()
    operation, _ = workflow(diagnostics=diagnostics)
    operation._diagnostics = diagnostics

    operation.apply(request())

    names = [t for kind, _, t in diagnostics.contents if kind == "game_run.name"]
    assert names == [{"run_id": str(RUN_ID), "name": "Marens Reise"}]
    assert "Marens Reise" not in repr(diagnostics.traced)
    assert "Marens Reise" not in repr(diagnostics.recorded)


def test_the_extraction_sees_the_freshly_generated_prose() -> None:
    extraction_port = FakeExtractionPort()
    operation, _ = workflow(extraction_port=extraction_port)

    operation.apply(request())

    assert extraction_port.call.request.narration == NARRATION


def test_the_extraction_lists_every_entry_but_never_the_player_input() -> None:
    """Jonas is neither in the input, the old prose nor the new narration."""
    port = FakeExtractionPort()
    operation, _ = workflow(extraction_port=port, player_input="Ich nehme die ZEBRAKARTE.")

    operation.apply(PlayStoryTurnRequest(RUN_ID, INITIATOR, INPUT_ID))

    assert " character Jonas" in port.call.request.world_state
    assert "ZEBRAKARTE" not in repr(port.call.request)


def test_an_approved_delta_reaches_the_next_revision() -> None:
    extraction_port = FakeExtractionPort(
        Success(
            TurnChangeCandidate(
                new_entities=(
                    CandidateEntity("wald", EntityKind.LOCATION, "Schwarzwald"),
                ),
                added_links=(CandidateLink("e1", "wald", RelationKind.RELATED_TO),),
                scene=(CandidateSceneReference("wald"),),
            )
        )
    )
    operation, _ = workflow(extraction_port=extraction_port)

    result = operation.apply(request())

    assert isinstance(result, Success), result
    labels = {entity.label for entity in result.data.state.world.entities}
    assert "Schwarzwald" in labels
    assert len(result.data.state.world.scene_location_ids) == 1


def test_without_world_tracking_the_turn_skips_extraction_and_still_commits() -> None:
    extraction_port = FakeExtractionPort(
        Failure(LLMError(LLMErrorKind.INVALID_RESPONSE, "Kein JSON."))
    )
    policy = FixedWorldTrackingPolicy(False)
    operation, store = workflow(extraction_port=extraction_port, world_tracking=policy)
    world_before = store.state.world

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert extraction_port.call is None
    assert policy.calls == 1
    assert result.data.state.revision == StateRevision(2)
    assert result.data.state.world == world_before
    assert result.data.proposed_changes is None
    assert store.committed.turn.narration == NARRATION


def test_without_world_tracking_summaries_continue() -> None:
    summary_port = FakeSummaryPort()
    operation, store = workflow(
        summary_port=summary_port, world_tracking=FixedWorldTrackingPolicy(False)
    )

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert summary_port.call is not None


def test_a_story_failure_leaves_the_state_untouched() -> None:
    operation, store = workflow(
        story_port=FakeStoryPort(
            Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Nicht erreichbar."))
        )
    )
    before = store.state

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.MODEL_FAILURE
    assert store.committed is None
    assert store.state == before


def test_an_extraction_failure_leaves_the_state_untouched() -> None:
    operation, store = workflow(
        extraction_port=FakeExtractionPort(
            Failure(LLMError(LLMErrorKind.INVALID_RESPONSE, "Kein JSON."))
        )
    )

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.INVALID_MODEL_RESPONSE
    assert store.committed is None


def test_an_unusable_proposal_still_commits_the_narrated_turn_without_world_changes() -> None:
    extraction_port = FakeExtractionPort(
        Success(
            TurnChangeCandidate(
                new_entities=(
                    CandidateEntity("wald", EntityKind.LOCATION, "Wald"),
                    CandidateEntity("wald", EntityKind.LOCATION, "Anderer Wald"),
                )
            )
        )
    )
    operation, store = workflow(extraction_port=extraction_port)

    result = operation.apply(request())

    assert isinstance(result, Success)
    assert store.committed is not None
    assert store.committed.turn.narration == NARRATION
    assert store.committed.changes.changes == ()


def test_an_identity_outside_the_run_cannot_play_a_turn() -> None:
    """Rejected by ``LoadGame``'s membership check before any turn logic runs.

    Access to a run (whose identities may play, view, or fork it) is enforced
    once, centrally, in ``LoadGame`` — not re-implemented per use case. See
    also the equivalent HTTP-level assertion in
    ``tests/api/test_api.py::test_api_rejects_a_turn_for_an_unknown_member``.
    """
    operation, store = workflow()

    result = operation.apply(
        PlayStoryTurnRequest(
            RUN_ID, RunInitiator("https://elsewhere.example", "stranger"), INPUT_ID
        )
    )

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunAccessDenied)
    assert store.committed is None


def test_director_control_without_a_bound_figure_can_still_play() -> None:
    operation, _ = workflow(run=run_with(controlled_entity_ids=()))

    result = operation.apply(request())

    assert isinstance(result, Success), result


def test_a_new_summary_segment_is_appended_at_an_interval_boundary() -> None:
    """With interval=1, every turn is itself a boundary (matches the old per-turn cadence)."""
    operation, store = workflow(summary_interval=1)

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert result.data.summary_failure is None
    assert store.committed.new_summary_segment is not None
    assert store.committed.new_summary_segment.text == "Maren hat das Wirtshaus verlassen."
    assert store.committed.new_summary_segment.from_sequence == StorySequence(2)
    assert store.committed.new_summary_segment.through_sequence == StorySequence(2)


def test_no_summary_segment_is_attempted_off_the_interval_boundary() -> None:
    summary_port = FakeSummaryPort()
    operation, store = workflow(summary_port=summary_port, summary_interval=4)

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert result.data.summary_failure is None
    assert store.committed.new_summary_segment is None
    assert summary_port.call is None


def test_the_summary_call_sees_only_its_own_window() -> None:
    """A summary call carries exactly its own window, never earlier segments."""
    summary_port = FakeSummaryPort()
    operation, _ = workflow(summary_port=summary_port, summary_interval=1)

    operation.apply(request())

    prepared = summary_port.call.request
    assert len(prepared.turns) == 1
    assert prepared.turns[0].player_input == "Ich gehe hinaus."
    assert prepared.turns[0].narration == NARRATION
    assert prepared.language == "de"


def test_the_summary_window_includes_prior_committed_turns_up_to_the_interval() -> None:
    """At interval=3 with two unsummarized turns, the window covers turns 1-3."""
    state = w.game_state((w.TAVERN,), "Erste Zeile.", "Zweite Zeile.")
    state = replace(state, story=replace(state.story, summaries=()))
    store = FakeStore(state, run_with())
    summary_port = FakeSummaryPort()
    operation, _ = workflow(summary_port=summary_port, store=store, summary_interval=3)

    operation.apply(request())

    prepared = summary_port.call.request
    assert len(prepared.turns) == 3
    assert prepared.turns[0].narration == "Erste Zeile."
    assert prepared.turns[1].narration == "Zweite Zeile."
    assert prepared.turns[2].player_input == "Ich gehe hinaus."


def test_a_failed_summary_still_persists_the_turn_and_stays_visible() -> None:
    """Prose and world changes are already paid for; losing them would be worse."""
    operation, store = workflow(
        summary_port=FakeSummaryPort(
            Failure(LLMError(LLMErrorKind.TIMEOUT, "Zeitüberschreitung."))
        ),
        summary_interval=1,
    )

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert result.data.state.revision == StateRevision(2)
    assert store.committed is not None
    assert store.committed.new_summary_segment is None
    assert result.data.summary_failure is not None
    assert result.data.summary_failure.kind is StoryTurnErrorKind.MODEL_TIMEOUT


def test_the_turn_is_narrated_from_the_text_of_the_stored_input() -> None:
    story_port = FakeStoryPort()
    operation, store = workflow(story_port=story_port, player_input="Ich öffne die Truhe.")

    result = operation.apply(request())

    assert isinstance(result, Success), result
    assert story_port.call is not None
    assert "Ich öffne die Truhe." in repr(story_port.call)
    assert store.committed.turn.player_input == "Ich öffne die Truhe."


def test_a_committed_turn_answers_its_stored_input_and_marks_it_done() -> None:
    operation, store = workflow()

    result = operation.apply(request())

    assert isinstance(result, Success), result
    stored = store.inputs.get(RUN_ID, INPUT_ID)
    assert stored.status.value == "done"
    assert stored.turn_id == store.committed.turn.id
    assert store.committed.input_id == INPUT_ID
    assert store.committed.turn.input_id == INPUT_ID


def test_playing_does_not_store_a_second_input() -> None:
    operation, store = workflow()

    operation.apply(request())

    assert list(store.inputs.inputs) == [INPUT_ID]


def test_an_input_that_is_not_pending_is_a_conflict_and_calls_no_model() -> None:
    story_port = FakeStoryPort()
    operation, store = workflow(story_port=story_port)
    store.inputs.mark_failed(RUN_ID, INPUT_ID, PlayerInputFailure("model_failure", "x"))

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunConflict)
    assert story_port.call is None
    assert store.committed is None


def test_an_unknown_input_is_not_found() -> None:
    operation, store = workflow()

    result = operation.apply(PlayStoryTurnRequest(RUN_ID, INITIATOR, sid("missing")))

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunNotFound)
    assert store.committed is None
