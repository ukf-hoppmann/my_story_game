"""``story-starter apk``: build the Android app in ``apk/`` on this computer."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess
from typing import Callable, Mapping

from .compose import ComposeError

HOST_VARIABLE = "STORY_GAME_HOST"
KEYSTORE_VARIABLE = "STORY_GAME_KEYSTORE"
STORE_PASSWORD_VARIABLE = "STORY_GAME_KEYSTORE_PASSWORD"
KEY_ALIAS_VARIABLE = "STORY_GAME_KEY_ALIAS"
KEY_PASSWORD_VARIABLE = "STORY_GAME_KEY_PASSWORD"
DEFAULT_KEY_ALIAS = "storygame"

MINIMUM_JAVA = 17
SDK_PACKAGES = ("platforms;android-36", "build-tools;36.0.0")
STUDIO_SDK_FOLDERS = (
    Path("Library") / "Android" / "sdk",
    Path("Android") / "Sdk",
    Path("AppData") / "Local" / "Android" / "Sdk",
)
"""Where Android Studio puts the SDK (macOS, Linux, Windows), below the home folder."""


@dataclass(frozen=True)
class BuildRequest:
    """What the command line says; ``None`` means "take it from the environment"."""

    host: str | None
    keystore: str | None
    debug: bool


@dataclass(frozen=True)
class BuiltApk:
    path: Path
    version: str
    version_code: int


def build_apk(
    repository_root: Path,
    request: BuildRequest,
    *,
    env: Mapping[str, str],
    home: Path,
    which: Callable[[str], str | None],
    ask_password: Callable[[str], str] | None,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> BuiltApk:
    """Check every requirement, then build with the Gradle wrapper.

    ``ask_password`` is ``None`` when nobody can be asked (no terminal). The
    passwords reach Gradle through the environment only.
    """
    host = _host(request.host or env.get(HOST_VARIABLE))
    _check_java(env, which, run)
    sdk = _sdk(env, home)
    build_env = {**env, "ANDROID_HOME": str(sdk)}
    if not request.debug:
        build_env.update(_signing(request.keystore, env, ask_password))

    project = repository_root / "apk"
    version = _version(project / "gradle.properties")
    kind = "debug" if request.debug else "release"
    wrapper = project / ("gradlew.bat" if os.name == "nt" else "gradlew")
    command = [
        str(wrapper),
        "--console=plain",
        f"-PstoryGameHost={host}",
        # A missing SDK package is reported, never installed on the side.
        "-Pandroid.builder.sdkDownload=false",
        f":app:assemble{kind.capitalize()}",
    ]
    exit_code = run(command, cwd=project, env=build_env).returncode
    if exit_code != 0:
        raise ComposeError(f"Der Bau ist fehlgeschlagen (Exit-Code {exit_code}); die Ursache steht oben.")

    apk = project / "app" / "build" / "outputs" / "apk" / kind / f"story-game-{version}-{kind}.apk"
    if not apk.is_file():
        raise ComposeError(f"Der Bau lief durch, aber {apk} fehlt.")
    major, minor, patch = (int(part) for part in version.split("."))
    return BuiltApk(apk, version, major * 10000 + minor * 100 + patch)


def _host(value: str | None) -> str:
    if not value:
        raise ComposeError(
            f"Die Domain des Frontends fehlt. Mit --host <Domain> angeben oder {HOST_VARIABLE} setzen."
        )
    host = value.strip()
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        raise ComposeError(
            f"„{value}“ ist keine Domain. Nur den Namen angeben, ohne https:// und ohne Pfad."
        )
    return host


def _check_java(
    env: Mapping[str, str],
    which: Callable[[str], str | None],
    run: Callable[..., subprocess.CompletedProcess],
) -> None:
    advice = f"Bitte ein JDK {MINIMUM_JAVA} oder neuer installieren und JAVA_HOME darauf setzen."
    # The Gradle wrapper prefers JAVA_HOME over the PATH; check the same one.
    java_home = env.get("JAVA_HOME")
    java = str(Path(java_home) / "bin" / "java") if java_home else which("java")
    if not java:
        raise ComposeError(f"Java wurde nicht gefunden. {advice}")
    try:
        result = run([java, "-version"], capture_output=True, text=True)
    except OSError as error:
        raise ComposeError(f"Java lässt sich nicht starten ({java}). {advice}") from error
    match = re.search(r'version "(\d+)(?:\.(\d+))?', f"{result.stderr}{result.stdout}")
    if result.returncode != 0 or not match:
        raise ComposeError(f"Java lässt sich nicht starten ({java}). {advice}")
    major = int(match.group(1))
    if major == 1:  # Java 8 and older call themselves 1.x.
        major = int(match.group(2) or 0)
    if major < MINIMUM_JAVA:
        raise ComposeError(f"Java {major} ist zu alt. {advice}")


def _sdk(env: Mapping[str, str], home: Path) -> Path:
    configured = env.get("ANDROID_HOME") or env.get("ANDROID_SDK_ROOT")
    candidates = [Path(configured)] if configured else [home / folder for folder in STUDIO_SDK_FOLDERS]
    sdk = next((folder for folder in candidates if folder.is_dir()), None)
    if sdk is None:
        raise ComposeError(
            "Das Android-SDK wurde nicht gefunden. Android Studio oder die Command-line Tools "
            "installieren und ANDROID_HOME auf den SDK-Ordner setzen (siehe apk/README.md)."
        )
    missing = [package for package in SDK_PACKAGES if not (sdk / Path(*package.split(";"))).is_dir()]
    if missing:
        names = " ".join(f'"{package}"' for package in missing)
        raise ComposeError(
            f"Im Android-SDK ({sdk}) fehlen Pakete. Installieren mit: sdkmanager {names} "
            "(oder im SDK Manager von Android Studio)."
        )
    return sdk


def _signing(
    keystore_option: str | None,
    env: Mapping[str, str],
    ask_password: Callable[[str], str] | None,
) -> dict[str, str]:
    value = keystore_option or env.get(KEYSTORE_VARIABLE)
    if not value:
        raise ComposeError(
            f"Der Signaturschlüssel fehlt. Mit --keystore <Pfad> angeben oder {KEYSTORE_VARIABLE} "
            "setzen. Zum Ausprobieren ohne Schlüssel: --debug."
        )
    # Gradle would read a relative path from apk/app, not from where the user stands.
    keystore = Path(value).expanduser().resolve()
    if not keystore.is_file():
        raise ComposeError(f"Den Signaturschlüssel gibt es nicht: {keystore}")
    password = env.get(STORE_PASSWORD_VARIABLE)
    if not password:
        if ask_password is None:
            raise ComposeError(f"Ohne Terminal muss {STORE_PASSWORD_VARIABLE} gesetzt sein.")
        password = ask_password("Passwort des Signaturschlüssels: ")
        if not password:
            raise ComposeError("Ohne Passwort lässt sich nicht signieren.")
    return {
        KEYSTORE_VARIABLE: str(keystore),
        STORE_PASSWORD_VARIABLE: password,
        KEY_ALIAS_VARIABLE: env.get(KEY_ALIAS_VARIABLE) or DEFAULT_KEY_ALIAS,
        KEY_PASSWORD_VARIABLE: env.get(KEY_PASSWORD_VARIABLE) or password,
    }


def _version(properties: Path) -> str:
    match = re.search(r"^apkVersion=(\d+\.\d+\.\d+)\s*$", properties.read_text(), re.MULTILINE)
    if not match:
        raise ComposeError(f"In {properties} fehlt apkVersion=MAJOR.MINOR.PATCH.")
    return match.group(1)
