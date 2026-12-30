from __future__ import annotations

from pathlib import Path

import pytest

from story_game.infrastructure.configuration import (
    AppConfigurationError,
    ModalAccount,
    ModalCredentials,
    SceneImageSettings,
    TomlAppConfigurationLoader,
    load_modal_accounts,
    load_secret_key,
)


def write(tmp_path: Path, document: str) -> Path:
    path = tmp_path / "app.toml"
    path.write_text(document, encoding="utf-8")
    return path


ENABLED = """
[scene_image]
enabled = true
turn_window = 4
width = 768
height = 512
refine = true
refine_model = "refine-x"
refine_strength = 0.5
compact_prompt_max_words = 40

[scene_image.modal]
url = "https://gpu.example/"
control_url = "https://control.example"
model = "z-image-turbo"
timeout_seconds = 300
negative_prompt = "blurry"
refine_negative_prompt = "ugly"
"""


def test_a_missing_file_or_section_means_the_feature_is_disabled(tmp_path: Path) -> None:
    loader = TomlAppConfigurationLoader()

    assert loader.load_scene_image(tmp_path / "missing.toml") == SceneImageSettings()
    assert loader.load_scene_image(write(tmp_path, "[logging]\n")).enabled is False


def test_a_complete_section_is_parsed(tmp_path: Path) -> None:
    settings = TomlAppConfigurationLoader().load_scene_image(write(tmp_path, ENABLED))

    assert settings.enabled is True
    assert (settings.turn_window, settings.width, settings.height) == (4, 768, 512)
    assert (settings.refine, settings.refine_model, settings.refine_strength) == (
        True,
        "refine-x",
        0.5,
    )
    assert settings.compact_prompt_max_words == 40
    modal = settings.modal
    assert modal.url == "https://gpu.example"
    assert modal.control_url == "https://control.example"
    assert (modal.model, modal.timeout_seconds) == ("z-image-turbo", 300)
    assert (modal.negative_prompt, modal.refine_negative_prompt) == ("blurry", "ugly")


def test_a_disabled_feature_needs_no_modal_table(tmp_path: Path) -> None:
    settings = TomlAppConfigurationLoader().load_scene_image(
        write(tmp_path, "[scene_image]\nenabled = false\n")
    )

    assert settings.enabled is False and settings.modal is None


@pytest.mark.parametrize(
    "document",
    [
        "[scene_image]\nenabled = true\n",
        ENABLED.replace('url = "https://gpu.example/"', ""),
        ENABLED.replace('model = "z-image-turbo"', ""),
        ENABLED.replace("refine_strength = 0.5", "refine_strength = 0.9"),
        ENABLED.replace("refine_strength = 0.5", "refine_strength = 0.05"),
        ENABLED.replace("turn_window = 4", "turn_window = 0"),
        ENABLED.replace("enabled = true", 'enabled = "yes"'),
        ENABLED.replace("[scene_image.modal]", 'provider = "other"\n[scene_image.modal]'),
        ENABLED.replace("width = 768", "width = true"),
        ENABLED.replace("[scene_image.modal]", "unknown = 1\n[scene_image.modal]"),
        ENABLED.replace("[scene_image.modal]", "[scene_image.modal]\nextra = 1"),
        ENABLED.replace("https://control.example", "not a url"),
    ],
)
def test_invalid_sections_are_rejected(tmp_path: Path, document: str) -> None:
    with pytest.raises(AppConfigurationError):
        TomlAppConfigurationLoader().load_scene_image(write(tmp_path, document))


STANDARD_URL = "https://gpu.example"


def accounts(tmp_path: Path, secrets: str) -> tuple[ModalAccount, ...]:
    config = write(tmp_path, ENABLED)
    (tmp_path / "scene_image.secrets.toml").write_text(secrets, encoding="utf-8")
    return load_modal_accounts(config, STANDARD_URL)


MODAL = '[modal]\nkey = "wk-1"\nsecret = "ws-2"\n'
PRIVATE = """
[accounts.privat]
label = "Privat"
url = "https://privat.example/"
key = "wk-3"
secret = "ws-4"
"""
STUDIO = """
[accounts.a-studio]
url = "https://studio.example"
key = "wk-5"
secret = "ws-6"
"""


def test_a_single_modal_token_is_the_standard_account_at_the_configured_url(
    tmp_path: Path,
) -> None:
    assert accounts(tmp_path, MODAL) == (
        ModalAccount("standard", "Standard", STANDARD_URL, ModalCredentials("wk-1", "ws-2")),
    )


def test_every_account_brings_its_own_url_and_token(tmp_path: Path) -> None:
    assert accounts(tmp_path, PRIVATE) == (
        ModalAccount(
            "privat", "Privat", "https://privat.example", ModalCredentials("wk-3", "ws-4")
        ),
    )


def test_the_standard_account_comes_first_then_the_order_of_the_file(tmp_path: Path) -> None:
    loaded = accounts(tmp_path, PRIVATE + STUDIO + MODAL)

    assert [account.account_id for account in loaded] == ["standard", "privat", "a-studio"]


def test_an_account_without_a_label_is_shown_by_its_id(tmp_path: Path) -> None:
    (account,) = accounts(tmp_path, STUDIO)

    assert account.label == "a-studio"


def test_a_missing_or_empty_secrets_file_has_no_accounts(tmp_path: Path) -> None:
    assert load_modal_accounts(write(tmp_path, ENABLED), STANDARD_URL) == ()
    assert accounts(tmp_path, "") == ()


@pytest.mark.parametrize(
    "secrets",
    [
        "not toml",
        "modal = 1\n",
        "accounts = 1\n",
        "[accounts]\nprivat = 1\n",
        "[other]\n",
        '[modal]\nkey = "wk-1"\n',
        MODAL + 'url = "https://gpu.example"\n',
        PRIVATE.replace('url = "https://privat.example/"', ""),
        PRIVATE.replace("https://privat.example/", "not a url"),
        PRIVATE.replace('key = "wk-3"', ""),
        PRIVATE.replace('secret = "ws-4"', ""),
        PRIVATE.replace('label = "Privat"', 'label = " "'),
        PRIVATE + 'extra = "x"\n',
        PRIVATE.replace("[accounts.privat]", '[accounts."mit leerzeichen"]'),
        MODAL + PRIVATE.replace("[accounts.privat]", "[accounts.standard]"),
    ],
)
def test_an_invalid_secrets_file_is_rejected_without_naming_a_token(
    tmp_path: Path, secrets: str
) -> None:
    with pytest.raises(AppConfigurationError) as raised:
        accounts(tmp_path, secrets)

    assert "wk-" not in str(raised.value) and "ws-" not in str(raised.value)


def test_the_repository_configuration_is_complete_whether_or_not_the_feature_is_on() -> None:
    path = Path(__file__).resolve().parents[3] / "configs" / "app.toml"

    settings = TomlAppConfigurationLoader().load_scene_image(path)

    assert settings.enabled is False or settings.modal is not None


def test_the_secret_key_is_read_from_the_secrets_file(tmp_path: Path) -> None:
    config = write(tmp_path, "")
    (tmp_path / "scene_image.secrets.toml").write_text(
        '[encryption]\nkey = "geheim"\n', encoding="utf-8"
    )

    assert load_secret_key(config) == "geheim"
    assert load_modal_accounts(config, "https://gpu.example") == ()


@pytest.mark.parametrize("document", [None, "", '[modal]\nkey = "a"\nsecret = "b"\n'])
def test_without_an_encryption_table_there_is_no_key(
    tmp_path: Path, document: str | None
) -> None:
    config = write(tmp_path, "")
    if document is not None:
        (tmp_path / "scene_image.secrets.toml").write_text(document, encoding="utf-8")

    assert load_secret_key(config) is None


@pytest.mark.parametrize(
    "document", ["[encryption]\n", '[encryption]\nkey = "a"\nmehr = 1\n', "kaputt ["]
)
def test_a_broken_encryption_table_is_refused(tmp_path: Path, document: str) -> None:
    config = write(tmp_path, "")
    (tmp_path / "scene_image.secrets.toml").write_text(document, encoding="utf-8")

    with pytest.raises(AppConfigurationError):
        load_secret_key(config)
