"""Transport shapes for the admin endpoints over the image catalog and setting."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import SecretStr, Field

from story_game.application.image_accounts import ImageAccountCheck
from story_game.application.image_catalog import (
    DEFAULT_MAX_LORAS,
    DEFAULT_REFINE_STRENGTH,
    PromptStyle,
    SkippedEntryKind,
)

from .common import APIModel

MAX_CATALOG_UPLOAD_CHARACTERS = 1_048_576


class ImageModelModel(APIModel):
    key: str
    name: str
    adapter_name: str
    prompt_style: PromptStyle
    lora_kind: str | None = None
    steps: int | None = None
    guidance: float | None = None
    capabilities: list[str] = Field(default_factory=list)


class ImageLoraModel(APIModel):
    file: str
    label: str
    group: str = ""
    kind: str
    strength: float
    min_strength: float | None = None
    max_strength: float | None = None
    trigger_words: list[str] = Field(default_factory=list)
    sensitive: bool = False
    model_keys: list[str] = Field(default_factory=list)
    description: str = ""
    assistant_notes: str = ""
    source_name: str | None = None


class ImageCatalogModel(APIModel):
    models: list[ImageModelModel] = Field(default_factory=list)
    loras: list[ImageLoraModel] = Field(default_factory=list)


class ImportImageCatalogRequestModel(APIModel):
    toml: str = Field(min_length=1, max_length=MAX_CATALOG_UPLOAD_CHARACTERS)


class SkippedCatalogEntryModel(APIModel):
    kind: SkippedEntryKind
    key: str
    reason: str


class ImageCatalogImportResultModel(APIModel):
    models_added: int
    models_updated: int
    loras_added: int
    loras_updated: int
    skipped: list[SkippedCatalogEntryModel] = Field(default_factory=list)


class SelectedLoraModel(APIModel):
    file: str = Field(min_length=1)
    weight: float
    trigger_words: list[str] = Field(default_factory=list)
    """Chosen trigger words; empty means all of the LoRA."""


class ImageGenerationSettingFieldsModel(APIModel):
    model_key: str = Field(min_length=1)
    loras: list[SelectedLoraModel] = Field(default_factory=list)
    max_loras: int = DEFAULT_MAX_LORAS
    refine_enabled: bool = False
    refine_model_key: str | None = None
    refine_strength: float = DEFAULT_REFINE_STRENGTH
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None


class ImageGenerationSettingVersionModel(ImageGenerationSettingFieldsModel):
    version_id: UUID
    created_at: datetime
    created_by: str | None = None
    is_active: bool


class ImageGenerationSettingResponseModel(APIModel):
    setting: ImageGenerationSettingVersionModel | None = None
    """``None`` until the admin saved a setting; the configured defaults apply then."""


class ImageGenerationSettingHistoryModel(APIModel):
    versions: list[ImageGenerationSettingVersionModel] = Field(default_factory=list)


class ImageAccountModel(APIModel):
    account_id: str
    label: str
    editable: bool = False
    readable: bool = True


class ImageAccountsModel(APIModel):
    """The configured accounts, never with address or token."""

    accounts: list[ImageAccountModel] = Field(default_factory=list)
    active_account_id: str | None = None
    """Renders the next image; can name an account that is no longer configured."""
    updated_at: datetime | None = None
    updated_by: str | None = None
    can_edit: bool = False
    """False while the server has no key to encrypt entered accounts with."""


class SaveImageAccountRequestModel(APIModel):
    """Entered access data; on a change an empty field keeps the stored value."""

    label: str = ""
    url: SecretStr | None = None
    key: SecretStr | None = None
    secret: SecretStr | None = None


class ImageAccountCheckModel(APIModel):
    status: ImageAccountCheck


class SavedImageAccountModel(APIModel):
    account_id: str
    accounts: ImageAccountsModel
    check: ImageAccountCheck


class SelectImageAccountRequestModel(APIModel):
    account_id: str
