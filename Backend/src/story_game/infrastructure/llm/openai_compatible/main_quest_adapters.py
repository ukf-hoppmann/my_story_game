"""The two main-quest calls over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.initialization_models import ProposedMainQuest
from story_game.application.llm import (
    LLMGenerationCall,
    MainQuestCheckPort,
    MainQuestCheckRequest,
    MainQuestDerivationPort,
    MainQuestDerivationRequest,
    MainQuestVerdict,
)

from . import main_quest_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat

CHECK_FORMAT: WireFormat[MainQuestCheckRequest, MainQuestVerdict] = WireFormat(
    main_quest_wire.build_check_request,
    lambda _call, response, _router: main_quest_wire.parse_check_response(response),
)
DERIVATION_FORMAT: WireFormat[MainQuestDerivationRequest, ProposedMainQuest] = (
    WireFormat(
        main_quest_wire.build_derivation_request,
        lambda _call, response, _router: main_quest_wire.parse_derivation_response(
            response
        ),
    )
)


class OpenAiCompatibleMainQuestCheckAdapter(
    OpenAiCompatibleTaskAdapter[MainQuestCheckRequest, MainQuestVerdict],
    MainQuestCheckPort,
):
    task = "main_quest_check"
    standard_format = CHECK_FORMAT
    invalid_answer = "hat keine gültige Antwort zur Hauptquest geliefert."

    def check(self, call: LLMGenerationCall[MainQuestCheckRequest]):
        return self._run(call)


class OpenAiCompatibleMainQuestDerivationAdapter(
    OpenAiCompatibleTaskAdapter[MainQuestDerivationRequest, ProposedMainQuest],
    MainQuestDerivationPort,
):
    task = "main_quest_next"
    standard_format = DERIVATION_FORMAT
    invalid_answer = "hat keine gültige neue Hauptquest geliefert."

    def derive(self, call: LLMGenerationCall[MainQuestDerivationRequest]):
        return self._run(call)


__all__ = [
    "CHECK_FORMAT",
    "DERIVATION_FORMAT",
    "OpenAiCompatibleMainQuestCheckAdapter",
    "OpenAiCompatibleMainQuestDerivationAdapter",
]
