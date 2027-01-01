"""Tests for ``story-starter apk``."""

from __future__ import annotations

from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from tools.story_starter.apk import BuildRequest, build_apk
from tools.story_starter.cli import build_parser, main
from tools.story_starter.compose import ComposeError

PASSWORD = "ganz-geheim-123"


class _Machine:
    """Answers ``java -version`` and stands in for the Gradle wrapper."""

    def __init__(self, root: Path, *, java_version: str = "21.0.2", exit_code: int = 0) -> None:
        self.root = root
        self.java_version = java_version
        self.exit_code = exit_code
        self.builds: list[tuple[list[str], Path, dict[str, str]]] = []

    def __call__(self, command, **options):
        if command[-1] == "-version":
            return subprocess.CompletedProcess(command, 0, "", f'openjdk version "{self.java_version}"\n')
        self.builds.append((list(command), options["cwd"], dict(options["env"])))
        if self.exit_code == 0:
            kind = "release" if command[-1].endswith("Release") else "debug"
            output = self.root / "apk" / "app" / "build" / "outputs" / "apk" / kind
            output.mkdir(parents=True, exist_ok=True)
            (output / f"story-game-1.2.3-{kind}.apk").write_bytes(b"apk")
        return subprocess.CompletedProcess(command, self.exit_code)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "apk").mkdir()
    (tmp_path / "apk" / "gradle.properties").write_text("# version\napkVersion=1.2.3\n")
    return tmp_path


@pytest.fixture
def sdk(tmp_path: Path) -> Path:
    folder = tmp_path / "sdk"
    (folder / "platforms" / "android-36").mkdir(parents=True)
    (folder / "build-tools" / "36.0.0").mkdir(parents=True)
    return folder


@pytest.fixture
def keystore(tmp_path: Path) -> Path:
    path = tmp_path / "story-game.keystore"
    path.write_bytes(b"key")
    return path


def _build(root: Path, env: dict[str, str], machine: _Machine, **changes: object):
    options: dict[str, object] = {
        "env": {"PATH": "/usr/bin", **env},
        "home": root / "home",
        "run": machine,
        "which": lambda name: f"/usr/bin/{name}",
        "ask_password": None,
    }
    request = BuildRequest(
        host=changes.pop("host", "game.example.com"),
        keystore=changes.pop("keystore", None),
        debug=changes.pop("debug", False),
    )
    options.update(changes)
    return build_apk(root, request, **options)


def test_release_build_calls_the_wrapper_and_names_file_and_version(root, sdk, keystore) -> None:
    machine = _Machine(root)
    env = {"ANDROID_HOME": str(sdk), "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD}

    result = _build(root, env, machine, keystore=str(keystore))

    command, cwd, build_env = machine.builds[0]
    assert Path(command[0]).name in {"gradlew", "gradlew.bat"}
    assert "-PstoryGameHost=game.example.com" in command
    assert "-Pandroid.builder.sdkDownload=false" in command
    assert command[-1] == ":app:assembleRelease"
    assert cwd == root / "apk"
    assert build_env["STORY_GAME_KEYSTORE"] == str(keystore)
    assert build_env["STORY_GAME_KEY_ALIAS"] == "storygame"
    assert build_env["STORY_GAME_KEYSTORE_PASSWORD"] == PASSWORD
    assert build_env["STORY_GAME_KEY_PASSWORD"] == PASSWORD
    assert PASSWORD not in " ".join(command)
    assert result.path == root / "apk/app/build/outputs/apk/release/story-game-1.2.3-release.apk"
    assert (result.version, result.version_code) == ("1.2.3", 10203)


def test_password_is_asked_hidden_when_it_is_not_set(root, sdk, keystore) -> None:
    machine = _Machine(root)
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        return PASSWORD

    _build(root, {"ANDROID_HOME": str(sdk)}, machine, keystore=str(keystore), ask_password=ask)

    assert len(prompts) == 1
    assert machine.builds[0][2]["STORY_GAME_KEYSTORE_PASSWORD"] == PASSWORD


def test_host_and_keystore_can_come_from_the_environment(root, sdk, keystore) -> None:
    machine = _Machine(root)
    env = {
        "ANDROID_HOME": str(sdk),
        "STORY_GAME_HOST": "env.example.com",
        "STORY_GAME_KEYSTORE": str(keystore),
        "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD,
        "STORY_GAME_KEY_ALIAS": "other",
    }

    _build(root, env, machine, host=None)

    command, _, build_env = machine.builds[0]
    assert "-PstoryGameHost=env.example.com" in command
    assert build_env["STORY_GAME_KEY_ALIAS"] == "other"


def test_debug_build_needs_no_keystore(root, sdk) -> None:
    machine = _Machine(root)

    result = _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True)

    assert machine.builds[0][0][-1] == ":app:assembleDebug"
    assert result.path.name == "story-game-1.2.3-debug.apk"


def test_sdk_is_found_where_android_studio_installs_it(root, sdk) -> None:
    machine = _Machine(root)
    studio = root / "home" / "Library" / "Android" / "sdk"
    studio.parent.mkdir(parents=True)
    sdk.rename(studio)

    _build(root, {}, machine, debug=True)

    assert machine.builds[0][2]["ANDROID_HOME"] == str(studio)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"host": None}, "--host"),
        ({"host": "https://game.example.com/"}, "ohne https://"),
        ({"keystore": None}, "--keystore"),
        ({"keystore": "/gibt/es/nicht.keystore"}, "nicht.keystore"),
        ({"which": lambda name: None}, "Java"),
        ({"ask_password": None}, "STORY_GAME_KEYSTORE_PASSWORD"),
        ({"ask_password": lambda prompt: ""}, "Passwort"),
    ],
)
def test_missing_requirement_is_explained_before_anything_is_built(
    root, sdk, keystore, changes, message
) -> None:
    machine = _Machine(root)
    options = {"keystore": str(keystore), **changes}

    with pytest.raises(ComposeError, match=message):
        _build(root, {"ANDROID_HOME": str(sdk)}, machine, **options)

    assert machine.builds == []


def test_missing_sdk_and_missing_sdk_package_are_explained(root, sdk) -> None:
    machine = _Machine(root)

    with pytest.raises(ComposeError, match="ANDROID_HOME"):
        _build(root, {}, machine, debug=True)
    (sdk / "build-tools" / "36.0.0").rmdir()
    with pytest.raises(ComposeError, match="sdkmanager"):
        _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True)

    assert machine.builds == []


def test_too_old_java_is_explained(root, sdk) -> None:
    machine = _Machine(root, java_version="1.8.0_402")

    with pytest.raises(ComposeError, match="17"):
        _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True)


def test_failed_build_is_reported_without_a_password(root, sdk, keystore) -> None:
    machine = _Machine(root, exit_code=1)
    env = {"ANDROID_HOME": str(sdk), "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD}

    with pytest.raises(ComposeError, match="fehlgeschlagen") as error:
        _build(root, env, machine, keystore=str(keystore))

    assert PASSWORD not in str(error.value)


def test_command_takes_no_password_and_needs_no_docker(capsys) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["apk", "--help"])
    assert "--password" not in capsys.readouterr().out

    with (
        patch("tools.story_starter.cli.ComposeRunner", side_effect=AssertionError("no docker")),
        patch("tools.story_starter.cli.build_apk", side_effect=ComposeError("kein SDK")) as build,
    ):
        assert main(["apk", "--host", "game.example.com", "--debug"]) == 1

    assert build.call_args.args[1] == BuildRequest(host="game.example.com", keystore=None, debug=True)
    assert "kein SDK" in capsys.readouterr().err
