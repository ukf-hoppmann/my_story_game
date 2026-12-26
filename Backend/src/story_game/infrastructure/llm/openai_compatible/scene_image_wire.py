"""Provider-agnostic request/response mapping for scene-image prompt calls."""

from __future__ import annotations

from story_game.application.llm import (
    CompactImagePromptRequest,
    LLMGenerationCall,
    SceneImagePromptRequest,
    SceneImagePromptText,
    SceneImageWorldContext,
)
from story_game.application.llm.turn_text import exchange_text

from .models import ChatMessage, ChatRequest, ChatResponse


def build_prompt_request(call: LLMGenerationCall[SceneImagePromptRequest]) -> ChatRequest:
    request = call.request
    turns = "\n\n".join(
        f"[turn {index}]\n{exchange_text(turn.player_input, turn.narration)}"
        for index, turn in enumerate(request.turns, start=1)
    )
    user = f"[language]\n{request.language}\n\n[turns]\n{turns}"
    if not request.world.is_empty:
        user += f"\n\n[world]\n{_render_world(request.world)}"
    return _chat(call, request.system_prompts, user)


_WORLD_NOTE = (
    "Hintergrundwissen aus dem Weltzustand. Die Züge unter [turns] sind maßgeblich: "
    "Widerspricht etwas hier dem Text der Züge, gilt der Text. Nutze diese Angaben "
    "nur, um Aussehen, Alter, Zustand und Ausrüstung zu ergänzen, die der Text nicht nennt."
)


def _render_world(world: SceneImageWorldContext) -> str:
    lines = [_WORLD_NOTE]
    if world.location is not None:
        lines.append(f"Ort: {_described(world.location.label, world.location.description)}")
    for character in world.characters:
        line = f"Figur: {_described(character.label, character.description)}"
        for name, text in (
            ("Alter", character.age),
            ("Geschlecht", character.gender),
            ("Aussehen", character.appearance),
        ):
            if text:
                line += f"\n  {name}: {text}"
        if character.conditions:
            conditions = ", ".join(
                _parenthesized(condition.name, condition.description)
                for condition in character.conditions
            )
            line += f"\n  Zustände: {conditions}"
        if character.items:
            items = ", ".join(
                _parenthesized(item.label, item.description) for item in character.items
            )
            line += f"\n  Besitz: {items}"
        lines.append(line)
    return "\n".join(lines)


def _described(label: str, description: str) -> str:
    return f"{label} – {description}" if description else label


def _parenthesized(label: str, description: str) -> str:
    return f"{label} ({description})" if description else label


def build_compact_request(call: LLMGenerationCall[CompactImagePromptRequest]) -> ChatRequest:
    request = call.request
    return _chat(
        call,
        request.system_prompts,
        f"[max_words]\n{request.max_words}\n\n[prompt]\n{request.prompt}",
    )


def parse_response(response: ChatResponse) -> SceneImagePromptText:
    text = response.text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    return SceneImagePromptText(text)


def _chat(call, system_prompts: tuple[str, ...], user: str) -> ChatRequest:
    return ChatRequest(
        model=call.model_selection.model_id,
        messages=(
            ChatMessage(role="system", content="\n\n".join(system_prompts)),
            ChatMessage(role="user", content=user),
        ),
        temperature=call.generation_options.temperature,
        max_tokens=call.generation_options.max_output_tokens,
    )


__all__ = ["build_compact_request", "build_prompt_request", "parse_response"]
