"""Adapters for the scene-image prompt ports over an OpenAI-compatible provider."""

from __future__ import annotations

from story_game.application.llm import (
    CompactImagePromptPort,
    CompactImagePromptRequest,
    LLMGenerationCall,
    SceneImagePromptPort,
    SceneImagePromptRequest,
    SceneImagePromptText,
)

from . import scene_image_wire
from .task_adapter import OpenAiCompatibleTaskAdapter, WireFormat


def _read(_call, response, _router) -> SceneImagePromptText:
    return scene_image_wire.parse_response(response)


PROMPT_FORMAT: WireFormat[SceneImagePromptRequest, SceneImagePromptText] = WireFormat(
    scene_image_wire.build_prompt_request, _read
)
COMPACT_FORMAT: WireFormat[CompactImagePromptRequest, SceneImagePromptText] = WireFormat(
    scene_image_wire.build_compact_request, _read
)


class _ImagePromptAdapter(OpenAiCompatibleTaskAdapter):
    invalid_answer = "hat keinen gültigen Bildprompt geliefert."

    def _adapter_name(self) -> str:
        # Die Bildprompt-Meldung nennt den Anzeigenamen unverändert.
        return self._provider_label


class OpenAiCompatibleSceneImagePromptAdapter(_ImagePromptAdapter, SceneImagePromptPort):
    task = "scene_image_prompt"
    standard_format = PROMPT_FORMAT

    def write(self, call: LLMGenerationCall[SceneImagePromptRequest]):
        return self._run(call)


class OpenAiCompatibleCompactImagePromptAdapter(_ImagePromptAdapter, CompactImagePromptPort):
    task = "compact_image_prompt"
    standard_format = COMPACT_FORMAT

    def compact(self, call: LLMGenerationCall[CompactImagePromptRequest]):
        return self._run(call)


__all__ = [
    "COMPACT_FORMAT",
    "OpenAiCompatibleCompactImagePromptAdapter",
    "OpenAiCompatibleSceneImagePromptAdapter",
    "PROMPT_FORMAT",
]
