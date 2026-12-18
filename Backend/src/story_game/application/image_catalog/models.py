"""Values of the image catalog: models, LoRAs and the generation setting."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from story_game.domain import StableId

DEFAULT_MIN_WEIGHT = 0.0
DEFAULT_MAX_WEIGHT = 2.0
DEFAULT_MAX_LORAS = 6
MAX_LORAS_LIMIT = 10
MIN_REFINE_STRENGTH = 0.1
MAX_REFINE_STRENGTH = 0.8
DEFAULT_REFINE_STRENGTH = 0.35
SDXL_REFINE_CAPABILITY = "sdxl_refine"


class PromptStyle(StrEnum):
    TAGS = "tags"
    """Short comma-separated image terms (SDXL)."""
    SENTENCES = "sentences"
    """Detailed sentences (Qwen, Krea 2, Z-Image, MiniMax)."""


@dataclass(frozen=True, slots=True)
class ImageModelEntry:
    key: str
    name: str
    adapter_name: str
    prompt_style: PromptStyle
    lora_kind: str | None = None
    steps: int | None = None
    guidance: float | None = None
    capabilities: tuple[str, ...] = ()

    @property
    def is_refine_model(self) -> bool:
        return SDXL_REFINE_CAPABILITY in self.capabilities


@dataclass(frozen=True, slots=True)
class ImageLoraEntry:
    file: str
    label: str
    kind: str
    strength: float
    model_keys: tuple[str, ...]
    group: str = ""
    min_strength: float | None = None
    max_strength: float | None = None
    trigger_words: tuple[str, ...] = ()
    sensitive: bool = False
    description: str = ""
    assistant_notes: str = ""
    source_name: str | None = None

    @property
    def lower_bound(self) -> float:
        return DEFAULT_MIN_WEIGHT if self.min_strength is None else self.min_strength

    @property
    def upper_bound(self) -> float:
        return DEFAULT_MAX_WEIGHT if self.max_strength is None else self.max_strength


@dataclass(frozen=True, slots=True)
class ImageCatalogData:
    """What one catalog file yields, in file order."""

    models: tuple[ImageModelEntry, ...]
    loras: tuple[ImageLoraEntry, ...]
    skipped: tuple[SkippedCatalogEntry, ...] = ()


class SkippedEntryKind(StrEnum):
    MODEL = "model"
    LORA = "lora"


@dataclass(frozen=True, slots=True)
class SkippedCatalogEntry:
    kind: SkippedEntryKind
    key: str
    reason: str


@dataclass(frozen=True, slots=True)
class CatalogUpsertCounts:
    models_added: int = 0
    models_updated: int = 0
    loras_added: int = 0
    loras_updated: int = 0


@dataclass(frozen=True, slots=True)
class ImageCatalogImported:
    counts: CatalogUpsertCounts
    skipped: tuple[SkippedCatalogEntry, ...] = ()


@dataclass(frozen=True, slots=True)
class ImageCatalogView:
    models: tuple[ImageModelEntry, ...]
    loras: tuple[ImageLoraEntry, ...]


@dataclass(frozen=True, slots=True)
class ImportImageCatalogRequest:
    text: str
    editor: str


@dataclass(frozen=True, slots=True)
class ListImageCatalogRequest:
    pass


@dataclass(frozen=True, slots=True)
class SelectedLora:
    file: str
    weight: float
    trigger_words: tuple[str, ...] = ()
    """The chosen trigger words; empty means all trigger words of the LoRA."""


@dataclass(frozen=True, slots=True)
class ImageGenerationSetting:
    model_key: str
    loras: tuple[SelectedLora, ...] = ()
    max_loras: int = DEFAULT_MAX_LORAS
    refine_enabled: bool = False
    refine_model_key: str | None = None
    refine_strength: float = DEFAULT_REFINE_STRENGTH
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None


@dataclass(frozen=True, slots=True)
class ImageGenerationSettingVersion:
    version_id: StableId
    setting: ImageGenerationSetting
    created_at: datetime
    created_by: str | None
    is_active: bool = field(default=True)


__all__ = [
    "CatalogUpsertCounts",
    "DEFAULT_MAX_LORAS",
    "DEFAULT_MAX_WEIGHT",
    "DEFAULT_MIN_WEIGHT",
    "DEFAULT_REFINE_STRENGTH",
    "ImageCatalogData",
    "ImageCatalogImported",
    "ImageCatalogView",
    "ImageGenerationSetting",
    "ImageGenerationSettingVersion",
    "ImageLoraEntry",
    "ImageModelEntry",
    "ImportImageCatalogRequest",
    "ListImageCatalogRequest",
    "MAX_LORAS_LIMIT",
    "MAX_REFINE_STRENGTH",
    "MIN_REFINE_STRENGTH",
    "PromptStyle",
    "SDXL_REFINE_CAPABILITY",
    "SelectedLora",
    "SkippedCatalogEntry",
    "SkippedEntryKind",
]
