"""Tests for ``story-starter apk``."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
from unittest.mock import patch

import pytest

from tools.story_starter.apk import (
    MINIMUM_JAVA,
    MINIMUM_NODE,
    SDK_PACKAGES,
    BuildRequest,
    build_apk,
)
from tools.story_starter.cli import build_parser, main
from tools.story_starter.compose import ComposeError

PASSWORD = "ganz-geheim-123"
KEY_PASSWORD = "auch-geheim-456"
REPOSITORY = Path(__file__).resolve().parents[2]


class _Machine:
    """Answers the version questions and stands in for npm, npx, and Gradle."""

    def __init__(
        self,
        root: Path,
        *,
        node_version: str = "24.4.1",
        java_version: str = "21.0.2",
        failing_step: str | None = None,
    ) -> None:
        self.root = root
        self.node_version = node_version
        self.java_version = java_version
        self.failing_step = failing_step
        self.probes: list[dict[str, str]] = []
        self.steps: list[tuple[list[str], Path, dict[str, str]]] = []

    def __call__(self, command, **options):
        if command[-1] in {"-version", "--version"}:
            self.probes.append(dict(options["env"]))
            if command[-1] == "-version":
                output = f'openjdk version "{self.java_version}"\n'
                return subprocess.CompletedProcess(command, 0, "", output)
            return subprocess.CompletedProcess(command, 0, f"v{self.node_version}\n", "")
        self.steps.append((list(command), options["cwd"], dict(options["env"])))
        if self.failing_step and self.failing_step in " ".join(command):
            return subprocess.CompletedProcess(command, 1)
        if command[-1].startswith(":app:assemble"):
            kind = "release" if command[-1].endswith("Release") else "debug"
            output = self.root / "apk" / "android" / "app" / "build" / "outputs" / "apk" / kind
            output.mkdir(parents=True, exist_ok=True)
            (output / f"story-game-1.2.3-{kind}.apk").write_bytes(b"apk")
        return subprocess.CompletedProcess(command, 0)

    def names(self) -> list[str]:
        return [" ".join([Path(command[0]).name, *command[1:]]) for command, _, _ in self.steps]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "apk" / "android").mkdir(parents=True)
    (tmp_path / "apk" / "android" / "gradle.properties").write_text("# version\napkVersion=1.2.3\n")
    return tmp_path


@pytest.fixture
def sdk(tmp_path: Path) -> Path:
    folder = tmp_path / "sdk"
    for package in SDK_PACKAGES:
        (folder / Path(*package.split(";"))).mkdir(parents=True)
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
        "windows": False,
    }
    request = BuildRequest(
        host=changes.pop("host", "game.example.com"),
        keystore=changes.pop("keystore", None),
        debug=changes.pop("debug", False),
    )
    options.update(changes)
    return build_apk(root, request, **options)


def test_release_build_runs_the_steps_in_order_and_names_file_and_version(root, sdk, keystore) -> None:
    machine = _Machine(root)
    env = {"ANDROID_HOME": str(sdk), "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD}

    result = _build(root, env, machine, keystore=str(keystore))

    assert machine.names() == [
        "npm ci --include=dev",
        "npm run build",
        "npx --no-install cap sync android",
        "gradlew --console=plain -Pandroid.builder.sdkDownload=false :app:assembleRelease",
    ]
    app, android = root / "apk", root / "apk" / "android"
    assert [cwd for _, cwd, _ in machine.steps] == [app, app, app, android]
    assert machine.steps[3][0][0] == str(android / "gradlew")
    assert machine.steps[1][2]["VITE_API_BASE_URL"] == "https://game.example.com"
    assert result.path == app / "releases" / "story-game-1.2.3-release.apk"
    assert result.path.read_bytes() == b"apk"
    assert (result.version, result.version_code) == ("1.2.3", 10203)


def test_only_gradle_learns_the_passwords(root, sdk, keystore) -> None:
    machine = _Machine(root)
    env = {
        "ANDROID_HOME": str(sdk),
        "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD,
        "STORY_GAME_KEY_PASSWORD": KEY_PASSWORD,
    }

    _build(root, env, machine, keystore=str(keystore))

    *others, gradle = machine.steps
    for other_env in [*machine.probes, *(step_env for _, _, step_env in others)]:
        assert PASSWORD not in other_env.values()
        assert KEY_PASSWORD not in other_env.values()
    assert gradle[2]["STORY_GAME_KEYSTORE"] == str(keystore)
    assert gradle[2]["STORY_GAME_KEY_ALIAS"] == "storygame"
    assert gradle[2]["STORY_GAME_KEYSTORE_PASSWORD"] == PASSWORD
    assert gradle[2]["STORY_GAME_KEY_PASSWORD"] == KEY_PASSWORD
    for command, _, _ in machine.steps:
        assert PASSWORD not in " ".join(command)
        assert KEY_PASSWORD not in " ".join(command)


def test_password_is_asked_hidden_when_it_is_not_set(root, sdk, keystore) -> None:
    machine = _Machine(root)
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        assert machine.steps == []
        prompts.append(prompt)
        return PASSWORD

    _build(root, {"ANDROID_HOME": str(sdk)}, machine, keystore=str(keystore), ask_password=ask)

    assert len(prompts) == 1
    assert machine.steps[-1][2]["STORY_GAME_KEYSTORE_PASSWORD"] == PASSWORD
    assert machine.steps[-1][2]["STORY_GAME_KEY_PASSWORD"] == PASSWORD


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

    assert machine.steps[1][2]["VITE_API_BASE_URL"] == "https://env.example.com"
    assert machine.steps[-1][2]["STORY_GAME_KEY_ALIAS"] == "other"


def test_debug_build_needs_no_keystore_and_gets_no_password(root, sdk) -> None:
    machine = _Machine(root)
    env = {"ANDROID_HOME": str(sdk), "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD}

    result = _build(root, env, machine, debug=True)

    assert machine.steps[-1][0][-1] == ":app:assembleDebug"
    assert PASSWORD not in machine.steps[-1][2].values()
    assert result.path == root / "apk" / "releases" / "story-game-1.2.3-debug.apk"


def test_a_new_build_replaces_its_own_version_and_keeps_others(root, sdk) -> None:
    releases = root / "apk" / "releases"
    releases.mkdir()
    (releases / "story-game-1.2.2-debug.apk").write_bytes(b"before")
    (releases / "story-game-1.2.3-debug.apk").write_bytes(b"old")

    _build(root, {"ANDROID_HOME": str(sdk)}, _Machine(root), debug=True)

    assert (releases / "story-game-1.2.3-debug.apk").read_bytes() == b"apk"
    assert (releases / "story-game-1.2.2-debug.apk").read_bytes() == b"before"


def test_windows_uses_the_command_files_and_the_batch_wrapper(root, sdk) -> None:
    machine = _Machine(root)

    _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True, windows=True)

    assert [Path(command[0]).name for command, _, _ in machine.steps] == [
        "npm.cmd",
        "npm.cmd",
        "npx.cmd",
        "gradlew.bat",
    ]


def test_sdk_is_found_where_android_studio_installs_it(root, sdk) -> None:
    machine = _Machine(root)
    studio = root / "home" / "Library" / "Android" / "sdk"
    studio.parent.mkdir(parents=True)
    sdk.rename(studio)

    _build(root, {}, machine, debug=True)

    assert machine.steps[-1][2]["ANDROID_HOME"] == str(studio)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"host": None}, "Domain des Backends fehlt.*--host"),
        ({"host": "https://game.example.com/"}, "ohne https://"),
        ({"keystore": None}, "--keystore"),
        ({"keystore": "/gibt/es/nicht.keystore"}, "nicht.keystore"),
        ({"which": lambda name: None}, "Node.js wurde nicht gefunden"),
        ({"which": lambda name: None if name == "npm" else name}, "npm wurde nicht gefunden"),
        ({"which": lambda name: None if name == "npx" else name}, "npx wurde nicht gefunden"),
        ({"which": lambda name: None if name == "java" else name}, "Java wurde nicht gefunden"),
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

    assert machine.steps == []


def test_all_missing_tools_are_named_at_once(root) -> None:
    machine = _Machine(root, node_version="22.12.0", java_version="17.0.9")

    with pytest.raises(ComposeError) as error:
        _build(root, {}, machine, debug=True)

    message = str(error.value)
    assert f"Node.js 22 ist zu alt. Bitte Node.js {MINIMUM_NODE}" in message
    assert f"Java 17 ist zu alt. Bitte ein JDK {MINIMUM_JAVA}" in message
    assert "ANDROID_HOME" in message
    assert machine.steps == []


def test_missing_sdk_packages_come_with_the_sdkmanager_command(root, sdk) -> None:
    machine = _Machine(root)
    for package in SDK_PACKAGES:
        (sdk / Path(*package.split(";"))).rmdir()

    with pytest.raises(ComposeError) as error:
        _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True)

    assert 'sdkmanager "platforms;android-37.0" "build-tools;36.0.0"' in str(error.value)
    assert machine.steps == []


def test_java_1_8_is_too_old(root, sdk) -> None:
    machine = _Machine(root, java_version="1.8.0_402")

    with pytest.raises(ComposeError, match="Java 8 ist zu alt"):
        _build(root, {"ANDROID_HOME": str(sdk)}, machine, debug=True)


@pytest.mark.parametrize(
    ("failing", "step", "count"),
    [("ci", "npm ci", 1), ("run build", "Web-Build", 2), ("cap sync", "cap sync", 3), ("assemble", "Gradle", 4)],
)
def test_failed_step_stops_the_build_and_is_named(root, sdk, keystore, failing, step, count) -> None:
    machine = _Machine(root, failing_step=failing)
    env = {"ANDROID_HOME": str(sdk), "STORY_GAME_KEYSTORE_PASSWORD": PASSWORD}

    with pytest.raises(ComposeError, match=f"{step}.*fehlgeschlagen") as error:
        _build(root, env, machine, keystore=str(keystore))

    assert len(machine.steps) == count
    assert PASSWORD not in str(error.value)


def test_requirements_match_what_the_app_is_built_with() -> None:
    app = REPOSITORY / "apk"
    lock = json.loads((app / "package-lock.json").read_text(encoding="utf-8"))
    node = lock["packages"]["node_modules/@capacitor/cli"]["engines"]["node"]
    assert node == f">={MINIMUM_NODE}.0.0"

    java = (app / "android/app/capacitor.build.gradle").read_text(encoding="utf-8")
    assert f"JavaVersion.VERSION_{MINIMUM_JAVA}" in java

    variables = (app / "android/variables.gradle").read_text(encoding="utf-8")
    compile_sdk = re.search(r"compileSdkVersion = (\d+)", variables).group(1)
    assert f"platforms;android-{compile_sdk}.0" in SDK_PACKAGES

    properties = (app / "android/gradle.properties").read_text(encoding="utf-8")
    assert re.search(r"^apkVersion=\d+\.\d+\.\d+$", properties, re.MULTILINE)


def test_command_takes_no_password_and_needs_no_docker(capsys) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["apk", "--help"])
    help_text = capsys.readouterr().out
    assert "--password" not in help_text
    assert "Backend" in help_text

    with (
        patch("tools.story_starter.cli.ComposeRunner", side_effect=AssertionError("no docker")),
        patch("tools.story_starter.cli.build_apk", side_effect=ComposeError("kein SDK")) as build,
    ):
        assert main(["apk", "--host", "game.example.com", "--debug"]) == 1

    assert build.call_args.args[1] == BuildRequest(host="game.example.com", keystore=None, debug=True)
    assert "kein SDK" in capsys.readouterr().err
