"""Model doubles and ready-made operations of the main-quest calls."""

from __future__ import annotations

from story_game.application import Success
from story_game.application.llm import (
    MainQuestAchievement,
    MainQuestOutcome,
    MainQuestPromptResolver,
    MainQuestVerdict,
)
from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.main_quest.check_main_quest import CheckMainQuest
from story_game.application.main_quest.derive_main_quest import DeriveMainQuest
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_generate_story import (
    PROMPT_ROOT,
    FixedConfigurationResolver,
)

NEXT_QUEST = ProposedMainQuest("Den Verräter finden", "Wer Bertram bezahlt, ist bekannt.")
OPEN = MainQuestVerdict(MainQuestOutcome.OPEN)
COUNTED = MainQuestAchievement("Du stehst im Geheimgang.", "s1", "Geheimgang betreten")
COMPLETED = MainQuestVerdict(MainQuestOutcome.OPEN, achieved=(COUNTED,))
"""Fills the only stage of a simple quest, which completes it."""


class ScriptedPort:
    """Answers one result per call, repeating the last one."""

    def __init__(self, *results) -> None:
        self.results = list(results)
        self.calls = []

    def _answer(self, call):
        self.calls.append(call)
        return self.results.pop(0) if len(self.results) > 1 else self.results[0]

    def check(self, call):
        return self._answer(call)

    def derive(self, call):
        return self._answer(call)


def resolver() -> MainQuestPromptResolver:
    return MainQuestPromptResolver(FilePromptPackageCatalog(PROMPT_ROOT))


def check_operation(port=None, configuration=None, diagnostics=None) -> CheckMainQuest:
    return CheckMainQuest(
        resolver(),
        configuration or FixedConfigurationResolver(),
        port or ScriptedPort(Success(OPEN)),
        diagnostics or FakeDiagnosticsLog(),
    )


def derive_operation(port=None, configuration=None, diagnostics=None) -> DeriveMainQuest:
    return DeriveMainQuest(
        resolver(),
        configuration or FixedConfigurationResolver(),
        port or ScriptedPort(Success(NEXT_QUEST)),
        diagnostics or FakeDiagnosticsLog(),
    )
