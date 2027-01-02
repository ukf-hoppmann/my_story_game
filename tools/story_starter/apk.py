"""``story-starter apk``: build the Android app in ``apk/`` on this computer."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Callable, Mapping, TypeVar

from .compose import ComposeError

T = TypeVar("T")

HOST_VARIABLE = "STORY_GAME_HOST"
KEYSTORE_VARIABLE = "STORY_GAME_KEYSTORE"
STORE_PASSWORD_VARIABLE = "STORY_GAME_KEYSTORE_PASSWORD"
KEY_ALIAS_VARIABLE = "STORY_GAME_KEY_ALIAS"
KEY_PASSWORD_VARIABLE = "STORY_GAME_KEY_PASSWORD"
DEFAULT_KEY_ALIAS = "storygame"
SIGNING_VARIABLES = (
    KEYSTORE_VARIABLE,
    STORE_PASSWORD_VARIABLE,
    KEY_ALIAS_VARIABLE,
    KEY_PASSWORD_VARIABLE,
)
"""Only Gradle gets these; npm and everything it starts must not see the passwords."""

# What the app in apk/ needs; a test compares this with the files of the app.
MINIMUM_NODE = 24  # Required by the Capacitor CLI (apk/package-lock.json).
MINIMUM_JAVA = 21  # Source level of the app (apk/android/app/capacitor.build.gradle).
SDK_PACKAGES = (
    "platforms;android-37.0",  # compileSdkVersion in apk/android/variables.gradle
    "build-tools;36.0.0",  # what the Android Gradle plugin 9.4 takes; check after an upgrade
)
STUDIO_SDK_FOLDERS = (
    Path("Library") / "Android" / "sdk",
    Path("Android") / "Sdk",
    Path("AppData") / "Local" / "Android" / "Sdk",
)
"""Where Android Studio puts the SDK (macOS, Linux, Windows), below the home folder."""

RELEASE_FOLDER = "releases"
"""Below ``apk/`` and ignored by Git: an APK holds the domain of the backend."""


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
    windows: bool = os.name == "nt",
) -> BuiltApk:
    """Check every requirement, then build the web part and the APK.

    ``ask_password`` is ``None`` when nobody can be asked (no terminal). The
    passwords reach Gradle through the environment only.
    """
    plain_env = {name: value for name, value in env.items() if name not in SIGNING_VARIABLES}
    npm_name, npx_name = ("npm.cmd", "npx.cmd") if windows else ("npm", "npx")
    problems: list[str] = []

    def check(step: Callable[[], T]) -> T | None:
        try:
            return step()
        except ComposeError as error:
            problems.append(str(error))
            return None

    host = check(lambda: _host(request.host or env.get(HOST_VARIABLE)))
    check(lambda: _check_node(plain_env, which, run))
    npm = check(lambda: _tool(npm_name, "npm", which))
    npx = check(lambda: _tool(npx_name, "npx", which))
    check(lambda: _check_java(plain_env, which, run))
    sdk = check(lambda: _sdk(env, home))
    if problems:
        raise ComposeError("\n".join(problems))

    app = repository_root / "apk"
    android = app / "android"
    version = _version(android / "gradle.properties")
    gradle_env = {**plain_env, "ANDROID_HOME": str(sdk)}
    if not request.debug:
        gradle_env.update(_signing(request.keystore, env, ask_password))

    def step(name: str, command: list[str], cwd: Path, step_env: Mapping[str, str]) -> None:
        try:
            exit_code = run(command, cwd=cwd, env=step_env).returncode
        except OSError as error:
            raise ComposeError(f"{name} lässt sich nicht starten: {error}") from error
        if exit_code != 0:
            raise ComposeError(f"{name} ist fehlgeschlagen (Exit-Code {exit_code}); die Ursache steht oben.")

    # --include=dev: the build tools are needed even with NODE_ENV=production.
    step("npm ci", [npm, "ci", "--include=dev"], app, plain_env)
    step("Der Web-Build", [npm, "run", "build"], app, {**plain_env, "VITE_API_BASE_URL": f"https://{host}"})
    step("cap sync", [npx, "--no-install", "cap", "sync", "android"], app, plain_env)
    kind = "debug" if request.debug else "release"
    step(
        "Der Gradle-Bau",
        [
            str(android / ("gradlew.bat" if windows else "gradlew")),
            "--console=plain",
            # A missing SDK package is reported, never installed on the side.
            "-Pandroid.builder.sdkDownload=false",
            f":app:assemble{kind.capitalize()}",
        ],
        android,
        gradle_env,
    )

    built = android / "app" / "build" / "outputs" / "apk" / kind / f"story-game-{version}-{kind}.apk"
    if not built.is_file():
        raise ComposeError(f"Der Bau lief durch, aber {built} fehlt.")
    apk = app / RELEASE_FOLDER / built.name
    try:
        apk.parent.mkdir(exist_ok=True)
        shutil.copyfile(built, apk)
    except OSError as error:
        raise ComposeError(f"Die APK ließ sich nicht nach {apk} kopieren: {error}. Sie liegt in {built}.") from error
    major, minor, patch = (int(part) for part in version.split("."))
    return BuiltApk(apk, version, major * 10000 + minor * 100 + patch)


def _host(value: str | None) -> str:
    if not value:
        raise ComposeError(
            f"Die Domain des Backends fehlt. Mit --host <Domain> angeben oder {HOST_VARIABLE} setzen."
        )
    host = value.strip()
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        raise ComposeError(
            f"„{value}“ ist keine Domain. Nur den Namen angeben, ohne https:// und ohne Pfad."
        )
    return host


def _tool(command: str, name: str, which: Callable[[str], str | None]) -> str:
    path = which(command)
    if not path:
        raise ComposeError(f"{name} wurde nicht gefunden. Es kommt mit Node.js {MINIMUM_NODE}.")
    return path


def _check_node(
    env: Mapping[str, str],
    which: Callable[[str], str | None],
    run: Callable[..., subprocess.CompletedProcess],
) -> None:
    advice = f"Bitte Node.js {MINIMUM_NODE} oder neuer installieren (https://nodejs.org)."
    node = which("node")
    if not node:
        raise ComposeError(f"Node.js wurde nicht gefunden. {advice}")
    try:
        result = run([node, "--version"], capture_output=True, text=True, env=env)
    except OSError as error:
        raise ComposeError(f"Node.js lässt sich nicht starten ({node}). {advice}") from error
    match = re.match(r"v(\d+)\.", result.stdout)
    if result.returncode != 0 or not match:
        raise ComposeError(f"Node.js lässt sich nicht starten ({node}). {advice}")
    if int(match.group(1)) < MINIMUM_NODE:
        raise ComposeError(f"Node.js {match.group(1)} ist zu alt. {advice}")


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
        result = run([java, "-version"], capture_output=True, text=True, env=env)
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
    # Gradle would read a relative path from apk/android/app, not from where the user stands.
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
