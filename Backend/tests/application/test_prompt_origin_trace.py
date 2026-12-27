"""TASK-076: every model-backed call traces where its prompt came from."""

from __future__ import annotations

from datetime import UTC, datetime

from story_game.application import Success
from story_game.application.diagnostics import Ident, ident_or_hash, short_hash
from story_game.application.extract_story_turn_changes import (
    ExtractStoryTurnChangesRequest,
    build_extract_story_turn_changes,
)
from story_game.application.initial_world_extraction import (
    ExtractInitialWorldState,
    ExtractInitialWorldStateRequest,
)
from story_game.application.llm import (
    ExtractionPromptSelectionResolver,
    InitialExtractionPromptSelectionResolver,
    InitialStoryText,
    StoryInitializationPromptResolver,
    StorySummaryText,
    SummarizedTurn,
    SummaryPromptSelectionResolver,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.application.story_initialization import (
    GenerateInitialStoryState,
    GenerateInitialStoryStateRequest,
)
from story_game.application.summarize_story import SummarizeStory, SummarizeStoryRequest
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import test_extract_story_turn_changes as extract_support
from tests.application import test_generate_story as generate_support
from tests.application import test_initial_world_extraction as initial_support
from tests.application import test_story_initialization as init_support
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

CATALOG = FilePromptPackageCatalog(generate_support.PROMPT_ROOT)


def origins(diagnostics: FakeDiagnosticsLog) -> list[dict[str, object]]:
    return [fields for step, fields in diagnostics.traced if step == "prompt_origin"]


def test_ident_or_hash_keeps_a_fitting_id_and_hashes_the_rest() -> None:
    assert ident_or_hash("story.base") == Ident("story.base")
    assert ident_or_hash("Mein Paket") == Ident(f"h-{short_hash('Mein Paket')}")


def test_generate_story_traces_package_directives_and_section_lengths() -> None:
    diagnostics = FakeDiagnosticsLog()
    request = generate_support.request()

    generate_support.operation(diagnostics=diagnostics).apply(request)

    (origin,) = origins(diagnostics)
    selection = generate_support.StoryPromptSelectionResolver(CATALOG).resolve(
        request.configuration
    )
    assert origin["task"] == Ident("generate_story")
    assert origin["package_id"] == Ident("story.base")
    assert origin["package_version"] == Ident("1")
    assert origin["prompt_ids"] == (
        Ident(selection.task.id),
        Ident("main_quest_narration"),
    )
    assert origin["directive_ids"] == tuple(Ident(d.id) for d in selection.directives)
    assert set(origin) >= {"system_chars", "configuration_chars", "world_chars", "story_chars", "input_chars"}
    assert origin["input_chars"] == len(request.player_input)


def test_story_initialization_traces_its_origin() -> None:
    diagnostics = FakeDiagnosticsLog()
    generator = init_support.RecordingGenerator(Success(InitialStoryText("Prosa.", ("Weiter",))))
    GenerateInitialStoryState(
        StoryInitializationPromptResolver(CATALOG),
        init_support.FixedConfigurationResolver(),
        generator,
        lambda: datetime(2026, 8, 10, tzinfo=UTC),
        diagnostics=diagnostics,
    ).apply(
        GenerateInitialStoryStateRequest(
            init_support.configuration(), "Maren geht los.", (init_support.player_character(),)
        )
    )

    (origin,) = origins(diagnostics)
    assert origin["task"] == Ident("story_initialization")
    assert origin["package_id"] == Ident("story.base")
    assert origin["input_chars"] == len("Maren geht los.")
    assert {"system_chars", "configuration_chars"} <= set(origin)
    assert origin["prompt_ids"] == (Ident("story_initialization"), Ident("main_quest_opening"))


def test_initial_world_extraction_traces_its_origin() -> None:
    diagnostics = FakeDiagnosticsLog()
    extractor = initial_support.RecordingExtractor(Success(WorldInitializationCandidate()))
    ExtractInitialWorldState(
        InitialExtractionPromptSelectionResolver(CATALOG),
        initial_support.FixedConfigurationResolver(),
        extractor,
        now=lambda: datetime(2026, 8, 19, tzinfo=UTC),
        diagnostics=diagnostics,
    ).apply(
        ExtractInitialWorldStateRequest(
            initial_support.configuration(),
            initial_support.story_state(),
            (initial_support.player_character(),),
        )
    )

    (origin,) = origins(diagnostics)
    assert origin["task"] == Ident("initial_world_extraction")
    assert origin["narration_chars"] == len("Maren und Alma betreten den alten Dungeon.")
    assert "system_chars" in origin


def test_turn_extraction_traces_its_origin() -> None:
    diagnostics = FakeDiagnosticsLog()
    request = extract_support.request()
    build_extract_story_turn_changes(
        ExtractionPromptSelectionResolver(CATALOG),
        extract_support.FixedConfigurationResolver(),
        extract_support.RecordingExtractor(Success(TurnChangeCandidate())),
        diagnostics,
    ).apply(request)

    (origin,) = origins(diagnostics)
    assert origin["task"] == Ident("extract_story_turn_changes")
    assert origin["narration_chars"] == len(extract_support.NARRATION)
    assert origin["world_chars"] > 0
    assert len(origin["prompt_ids"]) == 2  # task + option
    assert origin["with_evidence"] is True


class _Summarizer:
    def summarize(self, call):
        return Success(StorySummaryText("Zusammenfassung."))


def test_summary_traces_its_origin() -> None:
    diagnostics = FakeDiagnosticsLog()
    SummarizeStory(
        SummaryPromptSelectionResolver(CATALOG),
        generate_support.FixedConfigurationResolver(),
        _Summarizer(),
        diagnostics,
    ).apply(SummarizeStoryRequest((SummarizedTurn("Eingabe", "Erzählung"),), w.configuration()))

    (origin,) = origins(diagnostics)
    assert origin["task"] == Ident("summarize_story")
    assert origin["turns_chars"] == len("Eingabe") + len("Erzählung")
