"""Validated ``[scene_image]`` settings and the Modal accounts.

The feature is off unless ``enabled = true``: the target deployment may not
be able to reach Modal at all, so every default is the disabled state.
Credentials never live in ``app.toml``; the accounts are read from the
sibling, gitignored ``scene_image.secrets.toml`` (llm-integration §3).
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .app_config import AppConfigurationError

MIN_REFINE_STRENGTH = 0.1
MAX_REFINE_STRENGTH = 0.8

_STANDARD_ACCOUNT_ID = "standard"
_ACCOUNT_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


@dataclass(frozen=True, slots=True)
class ModalSettings:
    url: str
    control_url: str
    model: str
    timeout_seconds: float = 900.0
    negative_prompt: str | None = None
    refine_negative_prompt: str | None = None


@dataclass(frozen=True, slots=True)
class ModalCredentials:
    key: str
    secret: str

    @property
    def bearer(self) -> str:
        return f"{self.key}.{self.secret}"


@dataclass(frozen=True, slots=True)
class ModalAccount:
    """One Modal account that runs the image service: its address and its token."""

    account_id: str
    label: str
    url: str
    credentials: ModalCredentials
    editable: bool = False
    readable: bool = True
    """False for a stored account that cannot be decrypted; address and token are empty."""


@dataclass(frozen=True, slots=True)
class SceneImageSettings:
    enabled: bool = False
    turn_window: int = 3
    width: int = 1024
    height: int = 1024
    refine: bool = False
    refine_model: str = "juggernaut-xl-ragnarok"
    refine_strength: float = 0.35
    compact_prompt_max_words: int = 60
    modal: ModalSettings | None = None


_TOP_KEYS = {
    "enabled",
    "provider",
    "turn_window",
    "width",
    "height",
    "refine",
    "refine_model",
    "refine_strength",
    "compact_prompt_max_words",
    "modal",
}
_MODAL_KEYS = {
    "url",
    "control_url",
    "model",
    "timeout_seconds",
    "negative_prompt",
    "refine_negative_prompt",
}


def parse_scene_image(table: dict[str, Any], path: Path) -> SceneImageSettings:
    defaults = SceneImageSettings()
    _keys(table, _TOP_KEYS, "scene_image", path)
    enabled = _boolean(table.get("enabled", defaults.enabled), "scene_image.enabled", path)
    provider = table.get("provider", "modal")
    if provider != "modal":
        raise AppConfigurationError(f"{path}: scene_image.provider unterstützt nur 'modal'")
    refine_strength = _number(
        table.get("refine_strength", defaults.refine_strength),
        "scene_image.refine_strength",
        path,
    )
    if not MIN_REFINE_STRENGTH <= refine_strength <= MAX_REFINE_STRENGTH:
        raise AppConfigurationError(
            f"{path}: scene_image.refine_strength muss zwischen "
            f"{MIN_REFINE_STRENGTH} und {MAX_REFINE_STRENGTH} liegen"
        )
    modal_table = table.get("modal")
    modal = None
    if modal_table is not None:
        if not isinstance(modal_table, dict):
            raise AppConfigurationError(f"{path}: scene_image.modal muss eine Tabelle sein")
        modal = _modal(modal_table, path)
    elif enabled:
        raise AppConfigurationError(
            f"{path}: scene_image.modal fehlt, obwohl scene_image.enabled gesetzt ist"
        )
    return SceneImageSettings(
        enabled=enabled,
        turn_window=_positive_int(
            table.get("turn_window", defaults.turn_window), "scene_image.turn_window", path
        ),
        width=_positive_int(table.get("width", defaults.width), "scene_image.width", path),
        height=_positive_int(table.get("height", defaults.height), "scene_image.height", path),
        refine=_boolean(table.get("refine", defaults.refine), "scene_image.refine", path),
        refine_model=_text(
            table.get("refine_model", defaults.refine_model), "scene_image.refine_model", path
        ),
        refine_strength=refine_strength,
        compact_prompt_max_words=_positive_int(
            table.get("compact_prompt_max_words", defaults.compact_prompt_max_words),
            "scene_image.compact_prompt_max_words",
            path,
        ),
        modal=modal,
    )


def _modal(table: dict[str, Any], path: Path) -> ModalSettings:
    _keys(table, _MODAL_KEYS, "scene_image.modal", path)
    for required in ("url", "control_url", "model"):
        if required not in table:
            raise AppConfigurationError(f"{path}: scene_image.modal.{required} fehlt")
    return ModalSettings(
        url=_url(table["url"], "scene_image.modal.url", path),
        control_url=_url(table["control_url"], "scene_image.modal.control_url", path),
        model=_text(table["model"], "scene_image.modal.model", path),
        timeout_seconds=_number(
            table.get("timeout_seconds", 900.0), "scene_image.modal.timeout_seconds", path
        ),
        negative_prompt=_optional_text(
            table.get("negative_prompt"), "scene_image.modal.negative_prompt", path
        ),
        refine_negative_prompt=_optional_text(
            table.get("refine_negative_prompt"),
            "scene_image.modal.refine_negative_prompt",
            path,
        ),
    )


def load_secret_key(config_path: str | Path) -> str | None:
    """The key of ``[encryption]`` in ``scene_image.secrets.toml``, if there is one.

    It encrypts the accounts an admin enters; ``./story-starter upgrade``
    writes it.
    """
    path, document = _secrets(config_path)
    if "encryption" not in document:
        return None
    table = _table(document["encryption"], "encryption", path)
    _keys(table, {"key"}, "encryption", path)
    return _text(table.get("key"), "encryption.key", path)


def load_modal_accounts(
    config_path: str | Path, standard_url: str
) -> tuple[ModalAccount, ...]:
    """Read the accounts of ``scene_image.secrets.toml`` next to ``config_path``.

    ``[modal]`` holds only a token; it is the account ``standard`` at
    ``standard_url`` (``scene_image.modal.url``). Every ``[accounts.<id>]``
    names its own address. The standard account comes first, the others keep
    the order of the file. A missing file has no accounts.
    """
    path, document = _secrets(config_path)
    accounts: list[ModalAccount] = []
    if "modal" in document:
        table = _table(document["modal"], "modal", path)
        _keys(table, {"key", "secret"}, "modal", path)
        accounts.append(
            ModalAccount(
                _STANDARD_ACCOUNT_ID,
                "Standard",
                standard_url,
                _credentials(table, "modal", path),
            )
        )
    for account_id, entry in _table(document.get("accounts", {}), "accounts", path).items():
        if not _ACCOUNT_ID.fullmatch(account_id):
            raise AppConfigurationError(
                f"{path}: accounts darf nur Kennungen aus Buchstaben, Ziffern, '-' und '_'"
                " mit höchstens 64 Zeichen enthalten"
            )
        if account_id == _STANDARD_ACCOUNT_ID and "modal" in document:
            raise AppConfigurationError(
                f"{path}: accounts.{account_id} gibt es schon als [modal]"
            )
        accounts.append(_account(account_id, entry, path))
    return tuple(accounts)


def _secrets(config_path: str | Path) -> tuple[Path, dict[str, Any]]:
    """The secrets file next to ``config_path``; a missing one is empty."""
    path = Path(config_path).parent / "scene_image.secrets.toml"
    if not path.is_file():
        return path, {}
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise AppConfigurationError(
            f"Die Szenenbild-Secrets konnten nicht gelesen werden: {path}"
        ) from error
    _keys(document, {"modal", "accounts", "encryption"}, "der Secrets-Datei", path)
    return path, document


def _account(account_id: str, entry: Any, path: Path) -> ModalAccount:
    label = f"accounts.{account_id}"
    table = _table(entry, label, path)
    _keys(table, {"label", "url", "key", "secret"}, label, path)
    return ModalAccount(
        account_id,
        _text(table.get("label", account_id), f"{label}.label", path),
        _url(table.get("url"), f"{label}.url", path),
        _credentials(table, label, path),
    )


def _credentials(table: dict[str, Any], label: str, path: Path) -> ModalCredentials:
    return ModalCredentials(
        key=_text(table.get("key"), f"{label}.key", path),
        secret=_text(table.get("secret"), f"{label}.secret", path),
    )


def _table(value: Any, label: str, path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AppConfigurationError(f"{path}: {label} muss eine Tabelle sein")
    return value


def _keys(document: dict[str, Any], allowed: set[str], label: str, path: Path) -> None:
    unknown = set(document) - allowed
    if unknown:
        raise AppConfigurationError(
            f"{path}: Unbekannte Felder in {label}: {', '.join(sorted(unknown))}"
        )


def _boolean(value: Any, label: str, path: Path) -> bool:
    if not isinstance(value, bool):
        raise AppConfigurationError(f"{path}: {label} muss true oder false sein")
    return value


def _positive_int(value: Any, label: str, path: Path) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise AppConfigurationError(f"{path}: {label} muss eine positive ganze Zahl sein")
    return value


def _number(value: Any, label: str, path: Path) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise AppConfigurationError(f"{path}: {label} muss eine positive Zahl sein")
    return float(value)


def _text(value: Any, label: str, path: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AppConfigurationError(f"{path}: {label} muss nichtleerer Text sein")
    return value.strip()


def _optional_text(value: Any, label: str, path: Path) -> str | None:
    return None if value is None else _text(value, label, path)


def _url(value: Any, label: str, path: Path) -> str:
    text = _text(value, label, path)
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise AppConfigurationError(f"{path}: {label} muss eine HTTP- oder HTTPS-URL sein")
    return text.rstrip("/")


__all__ = [
    "MAX_REFINE_STRENGTH",
    "MIN_REFINE_STRENGTH",
    "ModalAccount",
    "ModalCredentials",
    "ModalSettings",
    "SceneImageSettings",
    "load_modal_accounts",
    "load_secret_key",
    "parse_scene_image",
]
