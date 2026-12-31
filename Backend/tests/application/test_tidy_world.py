"""The tidying call and its place next to the other calls (TASK-096)."""

from __future__ import annotations

from dataclasses import replace

from story_game.application import Failure, Success
from story_game.application.diagnostics import ModelCallFailed, WorldTidyFailed
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    ObsoleteEntry,
    ObsoleteReason,
    SummarizedTurn,
    WorldTidyPromptResolver,
    WorldTidyVerdict,
)
from story_game.application.resolve_mentioned_entities import ResolveMentionedEntities
from story_game.application.story_summary import SummaryWindow
from story_game.application.world_tidying.find_obsolete_entries import (
    FindObsoleteEntries,
)
from story_game.application.world_tidying.select_tidy_candidates import (
    SelectTidyCandidates,
)
from story_game.application.world_tidying.tidy_world import TidyWorld, TidyWorldRequest
from story_game.domain import (
    Fact,
    KnowledgeEntry,
    StorySequence,
    Visibility,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_generate_story import (
    PROMPT_ROOT,
    FixedConfigurationResolver,
)
from tests.ids import sid

VERDICT = WorldTidyVerdict((ObsoleteEntry("f1", ObsoleteReason.DONE),))
BROKEN = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Weg."))


class Port:
    def __init__(self, result=Success(VERDICT)) -> None:
        self.result = result
        self.calls = []

    def find(self, call):
        self.calls.append(call)
        return self.result


def game(**world):
    state = w.game_state((w.TAVERN,), "Alte Erzählung.", inputs=("GEHEIME EINGABE",))
    return replace(state, world=replace(state.world, **world)) if world else state


def window(state, through: int = 2) -> SummaryWindow:
    return SummaryWindow(
        StorySequence(1),
        StorySequence(through),
        (
            SummarizedTurn("GEHEIME EINGABE", "Alte Erzählung."),
            SummarizedTurn("noch eine EINGABE", "Neue Erzählung."),
        )[:through],
    )


def tidy(port=None, diagnostics=None, configuration=None) -> TidyWorld:
    diagnostics = diagnostics or FakeDiagnosticsLog()
    return TidyWorld(
        SelectTidyCandidates(ResolveMentionedEntities()),
        FindObsoleteEntries(
            WorldTidyPromptResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
            configuration or FixedConfigurationResolver(),
            port or Port(),
            diagnostics,
        ),
        diagnostics,
    )


def apply(operation, state, narration="Neue Erzählung.", summaries=None):
    result = operation.apply(TidyWorldRequest(state, narration, window(state)))
    assert isinstance(result, Success)
    return result.data


def secret_world():
    state = game()
    return replace(
        state,
        world=replace(
            state.world,
            facts=(
                Fact(sid("f-gold"), "Im Keller liegt Gold.", visibility=Visibility.director_only()),
                Fact(sid("f-debt"), "Sie schuldet Geld.", subject_id=w.MAREN),
            ),
            knowledge=(KnowledgeEntry(w.MAREN, sid("f-debt"), StorySequence(1)),),
        ),
    )


def test_the_answer_comes_back_with_the_meaning_of_its_handles() -> None:
    proposal = apply(tidy(), secret_world())

    assert proposal.entries == VERDICT.obsolete
    assert proposal.handles["f1"] == sid("f-gold")
    assert proposal.handles["f2"] == sid("f-debt")
    assert any(handle.startswith("i") for handle in proposal.handles)


def test_the_call_carries_the_entries_and_narrations_never_the_input() -> None:
    port = Port()
    resolver = FixedConfigurationResolver()

    apply(tidy(port, configuration=resolver), secret_world())

    (call,) = port.calls
    request = call.request
    assert resolver.task.value == "extraction"
    assert request.facts == (
        "f1: Im Keller liegt Gold. [geheim]",
        "f2: Maren: Sie schuldet Geld. (wissen: Maren)",
    )
    assert request.narrations == ("Alte Erzählung.", "Neue Erzählung.")
    assert request.items and request.items[0].startswith("i1: ")
    assert request.system_prompts[0].startswith("Du prüfst, was in der Welt")
    assert "EINGABE" not in repr(request)


def test_a_window_that_ends_before_the_new_turn_still_carries_it() -> None:
    port = Port()

    tidy(port).apply(TidyWorldRequest(game(), "Neue Erzählung.", window(game(), 1)))

    assert port.calls[0].request.narrations == ("Alte Erzählung.", "Neue Erzählung.")


def test_the_open_main_quest_and_the_latest_summaries_go_along() -> None:
    port = Port()
    state = secret_world()
    state = replace(state, world=replace(state.world, goals=w.goals()))

    apply(tidy(port), state)

    request = port.calls[0].request
    assert "Finde den Geheimgang" in request.main_quest
    assert request.summaries == tuple(s.text for s in state.story.summaries[-3:])


def test_with_quests_off_no_quest_goes_along() -> None:
    port = Port()
    state = secret_world()
    state = replace(
        state,
        world=replace(state.world, goals=w.goals()),
        configuration=replace(state.configuration, quests_enabled=False),
    )

    apply(tidy(port), state)

    assert port.calls[0].request.main_quest == ""


def test_with_nothing_to_offer_no_call_is_made() -> None:
    port = Port()

    proposal = apply(tidy(port), game(entities=(), facts=(), links=(), knowledge=(), goals=(), scene_location_ids=()))

    assert proposal is None
    assert port.calls == []


def test_a_failed_call_is_logged_and_not_repeated() -> None:
    port, diagnostics = Port(BROKEN), FakeDiagnosticsLog()

    proposal = apply(tidy(port, diagnostics), secret_world())

    assert proposal is None
    assert len(port.calls) == 1
    assert [e.task for e in diagnostics.recorded if isinstance(e, ModelCallFailed)] == [
        "world_tidy"
    ]
    assert [e.error_kind for e in diagnostics.recorded if isinstance(e, WorldTidyFailed)]


def test_who_forgot_a_fact_is_not_named_as_knowing_it() -> None:
    port = Port()
    state = secret_world()
    forgotten = KnowledgeEntry(
        w.MAREN, sid("f-debt"), StorySequence(1), StorySequence(2)
    )
    state = replace(state, world=replace(state.world, knowledge=(forgotten,)))

    apply(tidy(port), state)

    (call,) = port.calls
    assert call.request.facts[1] == "f2: Maren: Sie schuldet Geld."
