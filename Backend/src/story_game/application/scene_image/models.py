"""Typed values of the scene-image capability."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from story_game.application.image_catalog import (
    DEFAULT_REFINE_STRENGTH,
    MAX_REFINE_STRENGTH,
    MIN_REFINE_STRENGTH,
    PromptStyle,
)
from story_game.application.llm import SceneImageWorldContext, SummarizedTurn
from story_game.application.run_initiator import RunInitiator
from story_game.domain import GameConfiguration, StableId


class SceneImageStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class SceneImageDefaults:
    """Application-facing defaults and limits, resolved by the composition root."""

    turn_window: int = 3
    width: int = 1024
    height: int = 1024
    model: str | None = None
    refine: bool = False
    refine_model: str | None = None
    refine_strength: float = DEFAULT_REFINE_STRENGTH
    compact_prompt_max_words: int = 60
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None

    def __post_init__(self) -> None:
        if self.turn_window < 1:
            raise ValueError("turn_window muss mindestens 1 sein")
        if self.width < 1 or self.height < 1:
            raise ValueError("Bildbreite und -höhe müssen positiv sein")
        if not MIN_REFINE_STRENGTH <= self.refine_strength <= MAX_REFINE_STRENGTH:
            raise ValueError("refine_strength liegt außerhalb des erlaubten Bereichs")
        if self.compact_prompt_max_words < 1:
            raise ValueError("compact_prompt_max_words muss positiv sein")


@dataclass(frozen=True, slots=True)
class PlannedLora:
    """One LoRA of a plan: file, weight, and the words that trigger it."""

    file: str
    weight: float
    trigger_words: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PlannedRefine:
    """The second stage of a plan; ``negative_prompt`` is only set if the model uses one."""

    model: str
    strength: float
    negative_prompt: str | None = None


@dataclass(frozen=True, slots=True)
class ImageGenerationPlan:
    """Everything that makes one image, resolved when it is requested."""

    model: str | None
    prompt_style: PromptStyle
    loras: tuple[PlannedLora, ...]
    negative_prompt: str | None
    refine: PlannedRefine | None
    width: int
    height: int
    seed: int
    account_id: str | None = None
    """The account at the image provider; ``None`` when none is configured."""


@dataclass(frozen=True, slots=True)
class NewSceneImage:
    """What is stored when a generation is requested."""

    image_id: StableId
    run_id: StableId
    turn_sequence: int
    plan: ImageGenerationPlan
    created_at: datetime


@dataclass(frozen=True, slots=True)
class SceneImageRecord:
    """Stored metadata of one scene image, without its pixels."""

    image_id: StableId
    run_id: StableId
    turn_sequence: int
    status: SceneImageStatus
    model: str | None
    refine: bool
    refine_model: str | None
    refine_strength: float
    width: int
    height: int
    seed: int
    created_at: datetime
    prompt_style: PromptStyle = PromptStyle.SENTENCES
    loras: tuple[PlannedLora, ...] = ()
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None
    account_id: str | None = None
    prompt: str | None = None
    compact_prompt: str | None = None
    error_message: str | None = None
    completed_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class SceneImageContent:
    data: bytes
    content_type: str


@dataclass(frozen=True, slots=True)
class SceneImageJob:
    """Everything the background generation needs after a request was accepted."""

    record: SceneImageRecord
    turns: tuple[SummarizedTurn, ...]
    configuration: GameConfiguration
    world: SceneImageWorldContext = SceneImageWorldContext()
    """World-state facts of the scene, selected when the request was accepted."""


@dataclass(frozen=True, slots=True)
class SceneImageRequested:
    """Outcome of a request: the stored record and, if new, the job to run.

    ``job`` is ``None`` when an equivalent generation for the same turn is
    already running; the caller then reports the existing record instead of
    starting a second, paid generation.
    """

    record: SceneImageRecord
    job: SceneImageJob | None


@dataclass(frozen=True, slots=True)
class SceneImageCapabilities:
    """What the player UI needs: whether images are on, and how many turns feed one."""

    enabled: bool
    turn_window: int | None = None


@dataclass(frozen=True, slots=True)
class RenderLora:
    file: str
    weight: float


@dataclass(frozen=True, slots=True)
class ImageRefinement:
    prompt: str
    model: str | None
    strength: float
    negative_prompt: str | None = None


@dataclass(frozen=True, slots=True)
class ImageRenderRequest:
    """One render call; ``refinement`` asks for the optional second stage."""

    prompt: str
    seed: int
    width: int
    height: int
    model: str | None
    loras: tuple[RenderLora, ...] = ()
    negative_prompt: str | None = None
    refinement: ImageRefinement | None = None
    account_id: str | None = None

    def __post_init__(self) -> None:
        if not self.prompt.strip():
            raise ValueError("Der Bildprompt darf nicht leer sein")


@dataclass(frozen=True, slots=True)
class RenderedImage:
    data: bytes
    content_type: str

    def __post_init__(self) -> None:
        if not self.data:
            raise ValueError("Ein gerendertes Bild darf nicht leer sein")


@dataclass(frozen=True, slots=True)
class RequestSceneImageRequest:
    run_id: StableId
    initiator: RunInitiator
    turn_sequence: int | None = None
    """The turn the image is for; ``None`` means the latest turn."""


__all__ = [
    "ImageGenerationPlan",
    "PlannedLora",
    "PlannedRefine",
    "RenderLora",
    "ImageRefinement",
    "ImageRenderRequest",
    "NewSceneImage",
    "RenderedImage",
    "RequestSceneImageRequest",
    "SceneImageCapabilities",
    "SceneImageContent",
    "SceneImageDefaults",
    "SceneImageJob",
    "SceneImageRequested",
    "SceneImageRecord",
    "SceneImageStatus",
]
