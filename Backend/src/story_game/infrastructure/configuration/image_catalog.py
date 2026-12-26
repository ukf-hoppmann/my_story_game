"""Parse the local image catalog file (shared with the image_refiner tool).

The file is never part of the repository. Only models of kind ``t2i`` with the
``modal`` adapter and LoRAs that belong to such a model are used; everything
else is reported as skipped. Unknown fields and tables are allowed because
another tool reads the same file.
"""

from __future__ import annotations

import math
import re
import tomllib
from typing import Any, Literal, overload

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.image_catalog import (
    DEFAULT_MAX_WEIGHT,
    DEFAULT_MIN_WEIGHT,
    MAX_LORAS_LIMIT,
    ImageCatalogData,
    ImageCatalogError,
    ImageCatalogErrorKind,
    ImageCatalogParser,
    ImageLoraEntry,
    ImageModelEntry,
    PromptStyle,
    SkippedCatalogEntry,
    SkippedEntryKind,
)

_LORA_FILE = re.compile(r"^[^/\\.][^/\\]*\.safetensors$")
_STYLES = {
    "style.sdxl": PromptStyle.TAGS,
    "style.qwen-image": PromptStyle.SENTENCES,
    "style.z-image-turbo": PromptStyle.SENTENCES,
}
_WEIGHT_LIMIT = 2.0


class _Invalid(Exception):
    pass


class TomlImageCatalogParser(ImageCatalogParser):
    def parse(self, text: str) -> OperationResult[ImageCatalogData, ImageCatalogError]:
        try:
            document = tomllib.loads(text)
            return Success(_parse_document(document))
        except tomllib.TOMLDecodeError as error:
            return _invalid(f"Die Katalogdatei ist kein gültiges TOML: {error}")
        except _Invalid as error:
            return _invalid(str(error))


def _invalid(message: str) -> Failure[ImageCatalogError]:
    return Failure(ImageCatalogError(ImageCatalogErrorKind.INVALID_DOCUMENT, message))


def _parse_document(document: dict[str, Any]) -> ImageCatalogData:
    settings = document.get("settings", {})
    if isinstance(settings, dict) and "max_loras" in settings:
        value = settings["max_loras"]
        if not _is_int(value) or not 1 <= value <= MAX_LORAS_LIMIT:
            raise _Invalid(f"settings.max_loras muss eine Zahl von 1 bis {MAX_LORAS_LIMIT} sein")

    skipped: list[SkippedCatalogEntry] = []
    models: list[ImageModelEntry] = []
    for key, table in _tables(document, "template"):
        model = _parse_model(key, table, skipped)
        if model is not None:
            models.append(model)
    imported = {model.key for model in models}

    loras: list[ImageLoraEntry] = []
    for file, table in _tables(document, "lora"):
        lora = _parse_lora(file, table, imported, skipped)
        if lora is not None:
            loras.append(lora)
    return ImageCatalogData(tuple(models), tuple(loras), tuple(skipped))


def _tables(document: dict[str, Any], name: str) -> list[tuple[str, dict[str, Any]]]:
    section = document.get(name, {})
    if not isinstance(section, dict):
        raise _Invalid(f"[{name}] muss eine Tabelle sein")
    for key, table in section.items():
        if not isinstance(table, dict):
            raise _Invalid(f"[{name}.\"{key}\"] muss eine Tabelle sein")
    return list(section.items())


def _parse_model(
    key: str, table: dict[str, Any], skipped: list[SkippedCatalogEntry]
) -> ImageModelEntry | None:
    kind = table.get("kind")
    adapter = table.get("adapter")
    if kind != "t2i" or adapter != "modal":
        skipped.append(
            SkippedCatalogEntry(
                SkippedEntryKind.MODEL, key, f"Art {kind} / Adapter {adapter} wird nicht verwendet"
            )
        )
        return None
    style_name = table.get("prompt_style")
    style = _STYLES.get(style_name) if isinstance(style_name, str) else None
    if style is None:
        skipped.append(
            SkippedCatalogEntry(
                SkippedEntryKind.MODEL, key, f"unbekannter Prompt-Stil {style_name}"
            )
        )
        return None
    name = _text(table, "name", f"template {key}", required=True)
    adapter_name = _text(table, "adapter_name", f"template {key}", required=True)
    defaults = table.get("defaults", {})
    if not isinstance(defaults, dict):
        raise _Invalid(f"template {key}: defaults muss eine Tabelle sein")
    steps = defaults.get("steps")
    guidance = defaults.get("guidance")
    if steps is not None and (not _is_int(steps) or steps < 1):
        raise _Invalid(f"template {key}: steps muss eine positive ganze Zahl sein")
    if guidance is not None and (not _is_number(guidance) or guidance < 0):
        raise _Invalid(f"template {key}: guidance muss eine Zahl ab 0 sein")
    capabilities = table.get("capabilities", {})
    if not isinstance(capabilities, dict):
        raise _Invalid(f"template {key}: capabilities muss eine Tabelle sein")
    lora_kind = table.get("lora_kind")
    if lora_kind is not None and not isinstance(lora_kind, str):
        raise _Invalid(f"template {key}: lora_kind muss ein Text sein")
    return ImageModelEntry(
        key=key,
        name=name,
        adapter_name=adapter_name,
        prompt_style=style,
        lora_kind=None if lora_kind in (None, "", "none") else lora_kind,
        steps=steps,
        guidance=None if guidance is None else float(guidance),
        capabilities=tuple(capabilities),
    )


def _parse_lora(
    file: str,
    table: dict[str, Any],
    imported_models: set[str],
    skipped: list[SkippedCatalogEntry],
) -> ImageLoraEntry | None:
    where = f"lora {file}"
    if not _LORA_FILE.match(file):
        raise _Invalid(f"{where}: ungültiger Dateiname")
    models = table.get("models", [])
    if not isinstance(models, list) or not all(isinstance(m, str) for m in models):
        raise _Invalid(f"{where}: models muss eine Liste von Texten sein")
    kind = table.get("kind")
    used = tuple(m for m in models if m in imported_models)
    if not used or "partner_file" in table:
        reason = (
            "Video-LoRA (partner_file) wird nicht verwendet"
            if "partner_file" in table
            else "kein importiertes Bildmodell"
        )
        skipped.append(SkippedCatalogEntry(SkippedEntryKind.LORA, file, reason))
        return None
    if not isinstance(kind, str) or not kind.strip():
        raise _Invalid(f"{where}: kind darf nicht leer sein")
    label = _text(table, "label", where, required=True)
    strength = _weight(table, "strength", where, required=True)
    minimum = _weight(table, "min_strength", where)
    maximum = _weight(table, "max_strength", where)
    low = DEFAULT_MIN_WEIGHT if minimum is None else minimum
    high = DEFAULT_MAX_WEIGHT if maximum is None else maximum
    if not low <= strength <= high:
        raise _Invalid(f"{where}: strength {strength} liegt nicht zwischen {low} und {high}")
    if low > high:
        raise _Invalid(f"{where}: min_strength liegt über max_strength")
    return ImageLoraEntry(
        file=file,
        label=label,
        kind=kind.strip(),
        strength=strength,
        model_keys=used,
        group=_text(table, "group", where),
        min_strength=minimum,
        max_strength=maximum,
        trigger_words=_trigger_words(table.get("trigger_words", []), where),
        sensitive=_flag(table.get("sensitive", False), where),
        description=_text(table, "description", where),
        assistant_notes=_text(table, "assistant_notes", where),
        source_name=_text(table, "source_name", where) or None,
    )


def _text(table: dict[str, Any], name: str, where: str, *, required: bool = False) -> str:
    value = table.get(name, "")
    if not isinstance(value, str):
        raise _Invalid(f"{where}: {name} muss ein Text sein")
    value = value.strip()
    if required and not value:
        raise _Invalid(f"{where}: {name} darf nicht leer sein")
    return value


@overload
def _weight(
    table: dict[str, Any], name: str, where: str, *, required: Literal[True]
) -> float: ...


@overload
def _weight(table: dict[str, Any], name: str, where: str) -> float | None: ...


def _weight(table: dict[str, Any], name: str, where: str, *, required: bool = False) -> float | None:
    if name not in table:
        if required:
            raise _Invalid(f"{where}: {name} fehlt")
        return None
    value = table[name]
    if not _is_number(value) or not -_WEIGHT_LIMIT <= value <= _WEIGHT_LIMIT:
        raise _Invalid(f"{where}: {name} muss eine Zahl von -2 bis 2 sein")
    return float(value)


def _trigger_words(value: Any, where: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise _Invalid(f"{where}: trigger_words muss eine Liste sein")
    words: list[str] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise _Invalid(f"{where}: trigger_words darf nur nicht leere Texte enthalten")
        word = item.strip()
        if word.casefold() not in seen:
            seen.add(word.casefold())
            words.append(word)
    return tuple(words)


def _flag(value: Any, where: str) -> bool:
    if not isinstance(value, bool):
        raise _Invalid(f"{where}: sensitive muss true oder false sein")
    return value


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


__all__ = ["TomlImageCatalogParser"]
