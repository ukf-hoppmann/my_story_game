"""One provider of the composition root and the adapters built from a list of them."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from story_game.utils.logging.router import LogRouter

from .task_adapter import ChatClient, OpenAiCompatibleTaskAdapter, WireFormat


@dataclass(frozen=True, slots=True)
class TaskFormats:
    """Formats that differ from the standard, one field per task (``None``: standard)."""

    story_generation: WireFormat | None = None
    story_initialization: WireFormat | None = None
    initial_extraction: WireFormat | None = None
    turn_extraction: WireFormat | None = None
    summary: WireFormat | None = None
    main_quest_check: WireFormat | None = None
    main_quest_next: WireFormat | None = None
    scene_image_prompt: WireFormat | None = None
    compact_image_prompt: WireFormat | None = None


@dataclass(frozen=True, slots=True)
class ChatProvider:
    """One provider: its ID, display name, client and what differs from the standard.

    ``model_formats`` maps a model ID to the formats of that model; they win
    over the provider's ``formats``.
    """

    provider_id: str
    label: str
    client: ChatClient
    formats: TaskFormats = TaskFormats()
    model_formats: Mapping[str, TaskFormats] = field(default_factory=dict)


def adapters_by_provider(
    adapter_class: type[OpenAiCompatibleTaskAdapter],
    providers: Iterable[ChatProvider],
    router: LogRouter,
) -> dict[str, Any]:
    """One adapter of ``adapter_class`` per provider, keyed by provider ID.

    Typed ``Any`` because each routing adapter expects its own port type.
    """

    return {
        provider.provider_id: adapter_class(
            provider.client,
            provider.provider_id,
            provider.label,
            router,
            wire_format=getattr(provider.formats, adapter_class.task),
            model_formats={
                model_id: chosen
                for model_id, formats in provider.model_formats.items()
                if (chosen := getattr(formats, adapter_class.task)) is not None
            },
        )
        for provider in providers
    }


__all__ = ["ChatProvider", "TaskFormats", "adapters_by_provider"]
