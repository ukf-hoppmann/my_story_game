"""Deterministic, no-network LLM port doubles for exercising the real API.

Unlike ``tests/infrastructure/llm/lmstudio/human_test_support.py`` (which
talks to a live LM Studio for human inspection), these doubles let
``tests/api/test_api.py`` drive the real ``ProposeGameRun``/
``ConfirmGameRunProposal``/``PlayStoryTurn``/``StartPlaythrough`` workflows
end to end — real prompt
building, real domain validation, real (in-memory) persistence — without a
model server. Every candidate returned is deliberately empty: an empty
``WorldInitializationCandidate``/``TurnChangeCandidate`` is a structurally
valid "the model proposed nothing" result, which is enough to exercise the
success path without hand-authoring narrative entities.
"""

from __future__ import annotations

from story_game.application import InitialStoryText, StoryGenerationData, Success
from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationOptions,
    GenerationTask,
    MainQuestOutcome,
    MainQuestVerdict,
    ModelSelection,
    StorySummaryText,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)


class FakeGenerationConfigurationResolver:
    def resolve(self, task: GenerationTask):
        return Success(
            GenerationConfiguration(
                ModelSelection("fake-provider", f"fake-model-{task.value}"),
                GenerationOptions(),
            )
        )


class FakeStoryInitializationPort:
    def generate(self, call):
        return Success(
            InitialStoryText(
                "[Test] Eröffnungsprosa.",
                ("[Test] Option A", "[Test] Option B"),
                ProposedMainQuest("[Test] Quest", "[Test] Ziel der Quest.")
                if call.request.main_quest_wanted
                else None,
            )
        )


class UnreachableStoryInitializationPort:
    """Fails the test if ever called — for asserting an early validation
    rejection short-circuits before any model call is made."""

    def generate(self, call):
        raise AssertionError(
            "Der Modell-Port wurde aufgerufen, obwohl die Konfiguration vorher "
            "hätte abgelehnt werden müssen"
        )


class FakeInitialWorldExtractionPort:
    def extract(self, call):
        return Success(WorldInitializationCandidate())


class FakeStoryGenerationPort:
    def __init__(self, result=None) -> None:
        self.result = result

    def generate(self, call):
        if self.result is not None:
            return self.result
        return Success(
            StoryGenerationData(
                "[Test] Zugprosa.", ("[Test] Option A", "[Test] Option B")
            )
        )


class FakeTurnExtractionPort:
    def extract(self, call):
        return Success(TurnChangeCandidate())


class FakeMainQuestCheckPort:
    def check(self, call):
        return Success(MainQuestVerdict(MainQuestOutcome.OPEN))


class FakeMainQuestDerivationPort:
    def derive(self, call):
        return Success(
            ProposedMainQuest("[Test] Nächste Quest", "[Test] Ziel der Quest.")
        )


class FakeStorySummaryPort:
    def summarize(self, call):
        return Success(StorySummaryText("[Test] Zusammenfassung."))
