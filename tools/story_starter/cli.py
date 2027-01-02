"""Argument parsing and command dispatch for the Story Game launcher."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from getpass import getpass
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Mapping, Sequence

from .apk import BuildRequest, build_apk
from .compose import (
    KNOWN_SERVICES,
    SERVICE_CHOICES,
    ComposeConfig,
    ComposeError,
    ComposeRunner,
    parse_env_file,
    resolve_services,
)
from .export import export_run, format_runs, list_runs, select_run
from .health import backend_health, backend_port, wait_for_backend_health
from .secret_key import ensure_secret_key

DEFAULT_BENCH_LMSTUDIO_URL = "http://localhost:1234/v1"


@dataclass(frozen=True)
class Arguments:
    """Typed command-line values after argparse has validated them."""

    command: str
    services: tuple[str, ...] = ()
    compose_file: str | None = None
    env_file: str | None = None
    project_name: str | None = None
    follow: bool = False
    tail: str = "all"
    timestamps: bool = False
    yes: bool = False
    log: str | None = None
    log_file: str | None = None
    analysis_file: str | None = None
    port: int = 8765
    open_browser: bool = True
    bench_args: tuple[str, ...] = ()
    nr: int | None = None
    host: str | None = None
    keystore: str | None = None
    debug: bool = False


def _service_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "services",
        nargs="*",
        choices=SERVICE_CHOICES,
        metavar="{" + ",".join(SERVICE_CHOICES) + "}",
        help="Service(s), standardmäßig alle: " + ", ".join(KNOWN_SERVICES),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="story-starter",
        description="Verwaltet die lokale Story-Game-Umgebung über Docker Compose.",
        epilog="Services: " + ", ".join(KNOWN_SERVICES),
    )
    parser.add_argument(
        "--compose-file",
        metavar="PATH",
        help="Alternative Docker-Compose-Datei verwenden.",
    )
    parser.add_argument(
        "--env-file",
        metavar="PATH",
        help="Docker-Compose .env-Datei verwenden.",
    )
    parser.add_argument(
        "--project-name",
        metavar="NAME",
        help="Expliziten Docker-Compose-Projektnamen verwenden.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    start = subparsers.add_parser("start", help="Services starten, ohne neu zu bauen.")
    start.set_defaults(command="start")

    stop = subparsers.add_parser("stop", help="Alle Services stoppen und das Netzwerk entfernen.")
    stop.set_defaults(command="stop")

    down = subparsers.add_parser("down", help="Alle Services stoppen und Volumes entfernen (vollständiges Cleanup).")
    down.set_defaults(command="down")

    upgrade = subparsers.add_parser("upgrade", help="Backend-Image neu bauen und alle Services starten.")
    upgrade.set_defaults(command="upgrade")

    restart = subparsers.add_parser(
        "restart", help="Alle Services oder ausgewählte Services neu starten."
    )
    _service_argument(restart)
    restart.set_defaults(command="restart")

    status = subparsers.add_parser("status", help="Status der Services anzeigen.")
    _service_argument(status)
    status.set_defaults(command="status")

    logs = subparsers.add_parser("logs", help="Logs aller oder ausgewählter Services anzeigen.")
    _service_argument(logs)
    logs.add_argument("-f", "--follow", action="store_true", help="Logs fortlaufend verfolgen.")
    logs.add_argument("--tail", metavar="N", default="all", help="Letzte N Zeilen anzeigen.")
    logs.add_argument("--timestamps", action="store_true", help="Zeitstempel ausgeben.")
    logs.set_defaults(command="logs")

    check = subparsers.add_parser(
        "check", help="Compose-Konfiguration, laufende Services und Backend prüfen."
    )
    check.set_defaults(command="check")

    clean = subparsers.add_parser(
        "clean", help="Lokale Datenbank löschen und mit leerem Schema neu starten."
    )
    clean.add_argument(
        "--yes",
        action="store_true",
        help="Datenbank-Reset ohne interaktive Sicherheitsabfrage bestätigen.",
    )
    clean.set_defaults(command="clean")

    reset_auth = subparsers.add_parser(
        "reset-auth",
        help="Keycloak-Daten löschen und den Realm neu aus der Realm-Datei importieren.",
    )
    reset_auth.add_argument(
        "--yes",
        action="store_true",
        help="Keycloak-Reset ohne interaktive Sicherheitsabfrage bestätigen.",
    )
    reset_auth.set_defaults(command="reset-auth")

    export = subparsers.add_parser(
        "export",
        help="Eine Story mit Historie, Logs und Einstellungen als ZIP exportieren.",
    )
    export.add_argument(
        "--nr", type=int, metavar="N", help="Nummer aus der Liste; ohne Angabe wird gefragt."
    )
    export.set_defaults(command="export")

    content_log = subparsers.add_parser(
        "content-log",
        help="Inhaltslog im Browser ansehen (eigenständiges Tool, braucht kein Docker).",
    )
    content_log.add_argument(
        "--log", metavar="PATH", help="Inhaltsdatei (Standard: Backend/logs/story-game.content.jsonl)."
    )
    content_log.add_argument(
        "--log-file", metavar="PATH", help="Betriebslog (Standard: story-game.log neben der Inhaltsdatei)."
    )
    content_log.add_argument(
        "--analysis-file",
        metavar="PATH",
        help="Analysedatei (Standard: story-game.debug.jsonl neben der Inhaltsdatei).",
    )
    content_log.add_argument("--port", type=int, default=8765, help="Port (Standard: 8765).")
    content_log.add_argument(
        "--no-open", dest="open_browser", action="store_false", help="Browser nicht öffnen."
    )
    content_log.set_defaults(command="content-log")

    apk = subparsers.add_parser(
        "apk",
        help="Android-App (APK) auf diesem Rechner bauen (braucht Node.js, JDK und Android-SDK, kein Docker).",
    )
    apk.add_argument("--host", metavar="DOMAIN", help="Domain des Backends ohne https:// (sonst STORY_GAME_HOST).")
    apk.add_argument(
        "--keystore",
        metavar="PATH",
        help="Signaturschlüssel (sonst STORY_GAME_KEYSTORE); Passwort aus "
        "STORY_GAME_KEYSTORE_PASSWORD oder verdeckte Abfrage.",
    )
    apk.add_argument("--debug", action="store_true", help="Testausgabe ohne Signaturschlüssel bauen.")
    apk.set_defaults(command="apk")

    bench = subparsers.add_parser(
        "bench",
        add_help=False,
        help="Extraktions-Vergleichstool starten: bench list | run | report | compare (alle Optionen werden durchgereicht).",
    )
    bench.add_argument("bench_args", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    bench.set_defaults(command="bench")
    return parser


def _arguments(namespace: argparse.Namespace) -> Arguments:
    return Arguments(
        command=namespace.command,
        services=tuple(getattr(namespace, "services", ())),
        compose_file=namespace.compose_file,
        env_file=namespace.env_file,
        project_name=namespace.project_name,
        follow=getattr(namespace, "follow", False),
        tail=getattr(namespace, "tail", "all"),
        timestamps=getattr(namespace, "timestamps", False),
        yes=getattr(namespace, "yes", False),
        log=getattr(namespace, "log", None),
        log_file=getattr(namespace, "log_file", None),
        analysis_file=getattr(namespace, "analysis_file", None),
        port=getattr(namespace, "port", 8765),
        open_browser=getattr(namespace, "open_browser", True),
        bench_args=tuple(getattr(namespace, "bench_args", ())),
        nr=getattr(namespace, "nr", None),
        host=getattr(namespace, "host", None),
        keystore=getattr(namespace, "keystore", None),
        debug=getattr(namespace, "debug", False),
    )


def _start(runner: ComposeRunner, *, build: bool) -> None:
    port = backend_port()
    arguments = ["up"]
    if build:
        # --build only rebuilds images with a Dockerfile (backend); frontend
        # has none and just runs "npm install" against the bind-mounted
        # source at container start. Compose otherwise never recreates a
        # container whose config (image, command, volumes, ...) is
        # unchanged — a changed package.json alone would not trigger a
        # fresh npm install, silently leaving new dependencies missing in
        # the container's node_modules volume. --force-recreate on upgrade
        # (not on plain start, which should stay fast) closes that gap.
        arguments.extend(["--build", "--force-recreate"])
    arguments.extend(["--detach", "--wait", *KNOWN_SERVICES])
    runner.run(arguments)
    print("Story Game läuft.")
    print("  App:        http://storygame.localhost/")
    print("  Backend:    http://backend.storygame.localhost/")
    print("  Swagger UI: http://backend.storygame.localhost/docs")
    print("  OpenAPI:    http://backend.storygame.localhost/openapi.json")
    print("  ReDoc:      http://backend.storygame.localhost/redoc")
    print(f"  Backend (direct, bypassing nginx): http://localhost:{port}")


def _restart(runner: ComposeRunner, services: Sequence[str]) -> None:
    selected = resolve_services(services)
    if "backend" in selected:
        backend_port()
    runner.run(["restart", *selected])
    if "backend" in selected:
        healthy, detail = wait_for_backend_health()
        if not healthy:
            raise ComposeError(f"Backend ist nach dem Neustart nicht gesund: {detail}")
    print(f"Neu gestartet: {', '.join(selected)}")


def _status(runner: ComposeRunner, services: Sequence[str]) -> None:
    selected = resolve_services(services)
    runner.run(["ps", "--all", *selected])


def _logs(runner: ComposeRunner, arguments: Arguments) -> None:
    selected = resolve_services(arguments.services)
    command = ["logs"]
    if arguments.follow:
        command.append("--follow")
    if arguments.timestamps:
        command.append("--timestamps")
    command.extend(["--tail", arguments.tail])
    command.extend(selected)
    runner.run(command)


def _check(runner: ComposeRunner) -> int:
    runner.run(["config", "--quiet"])
    running = runner.run(["ps", "--status", "running", "--services"], capture_output=True)
    running_services = set((running.stdout or "").split())
    print("Compose-Konfiguration: OK")
    print("Laufende Services: " + (", ".join(sorted(running_services)) or "keine"))
    healthy, detail = backend_health()
    if healthy:
        print(f"Backend: OK ({detail})")
        return 0
    print(f"Backend: FEHLER ({detail})", file=sys.stderr)
    return 1


def _confirm(confirmed: bool, *, command: str, warning: str, aborted: str) -> None:
    if confirmed:
        return
    if not sys.stdin.isatty():
        raise ComposeError(f"{command} benötigt in nicht-interaktiven Aufrufen die Option --yes.")
    answer = input(f"WARNUNG: {warning} Fortfahren? [y/N] ")
    if answer.strip().lower() not in {"y", "yes", "j", "ja"}:
        raise ComposeError(aborted)


def _confirm_clean(confirmed: bool) -> None:
    _confirm(
        confirmed,
        command="clean",
        warning="Alle lokalen Story-Game-Daten werden gelöscht.",
        aborted="Datenbank-Reset abgebrochen.",
    )


def _clean(runner: ComposeRunner, *, confirmed: bool) -> None:
    backend_port()
    _confirm_clean(confirmed)
    runner.run(["down", "--volumes"])
    _start(runner, build=False)
    print("Datenbank wurde zurückgesetzt und das Schema neu initialisiert.")


KEYCLOAK_SERVICES = ("keycloak", "keycloak-postgres")
KEYCLOAK_DB_VOLUME = "story-game-keycloak-db-data"


def _reset_auth(runner: ComposeRunner, *, confirmed: bool) -> None:
    backend_port()
    _confirm(
        confirmed,
        command="reset-auth",
        warning="Alle Keycloak-Daten (Realm, Nutzer, Sessions) werden gelöscht und neu importiert.",
        aborted="Keycloak-Reset abgebrochen.",
    )
    volume = runner.volume_name(KEYCLOAK_DB_VOLUME)
    runner.run(["rm", "--stop", "--force", *KEYCLOAK_SERVICES])
    runner.remove_volume(volume)
    _start(runner, build=False)
    print("Keycloak wurde zurückgesetzt und der Realm neu importiert.")


def _content_log(arguments: Arguments) -> int:
    # Independent tool: it needs no Compose stack, so it runs before Docker is checked.
    from tools.content_log_web import main as content_log_web

    argv = ["--port", str(arguments.port)]
    if arguments.log:
        argv.insert(0, arguments.log)
    if arguments.log_file:
        argv += ["--log-file", arguments.log_file]
    if arguments.analysis_file:
        argv += ["--analysis-file", arguments.analysis_file]
    if arguments.open_browser:
        argv.append("--open")
    return content_log_web(argv)


def _export(runner: ComposeRunner, *, number: int | None) -> None:
    runs = list_runs(runner)
    if not runs:
        raise ComposeError("Es gibt noch keine Story.")
    print(format_runs(runs, width=shutil.get_terminal_size((120, 24)).columns))
    run = select_run(runs, number, ask=input if sys.stdin.isatty() else None)
    archive = export_run(runner, run, now=datetime.now())
    print(f"Exportiert: {archive}")
    print("Die ZIP enthält Story-Texte, im Logmodus debug auch die anderer Stories.")


def _venv_python(repository_root: Path) -> Path:
    scripts = repository_root / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    return scripts / ("python.exe" if os.name == "nt" else "python")


def _bench_dsn(env: Mapping[str, str], file_values: Mapping[str, str]) -> str:
    """Mirror the DSN pieces of compose.yaml (host side, published Postgres port)."""

    def value(key: str, default: str) -> str:
        return env.get(key) or file_values.get(key) or default

    return (
        f"postgresql://{value('POSTGRES_USER', 'story_game')}:{value('POSTGRES_PASSWORD', 'story_game_dev')}"
        f"@localhost:{value('POSTGRES_HOST_PORT', '5433')}/{value('POSTGRES_DB', 'story_game')}"
    )


def _bench(arguments: Arguments) -> int:
    # Independent tool: it needs the backend packages from .venv, not Docker.
    config = ComposeConfig.from_arguments(arguments.compose_file, arguments.env_file, arguments.project_name)
    root = config.repository_root
    python = _venv_python(root)
    if not python.is_file():
        print(
            "Fehler: Die virtuelle Umgebung .venv fehlt. Einmalig einrichten:\n"
            "  python3 -m venv .venv\n"
            "  .venv/bin/pip install -e Backend",
            file=sys.stderr,
        )
        return 1
    file_values = parse_env_file(config.env_file) if config.env_file and config.env_file.is_file() else {}
    env = dict(os.environ)
    env.setdefault("STORY_GAME_POSTGRES_DSN", _bench_dsn(os.environ, file_values))
    bench_args = list(arguments.bench_args)
    if bench_args[:1] == ["run"] and not any(
        a == "--lmstudio-url" or a.startswith("--lmstudio-url=") for a in bench_args
    ):
        bench_args += ["--lmstudio-url", env.get("STORY_GAME_BENCH_LMSTUDIO_URL") or DEFAULT_BENCH_LMSTUDIO_URL]
    return subprocess.run(
        [str(python), "-m", "tools.extraction_bench", *bench_args], cwd=root, env=env
    ).returncode


def _apk(arguments: Arguments) -> int:
    # Independent tool: it needs a JDK and the Android SDK, not Docker.
    built = build_apk(
        Path(__file__).resolve().parents[2],
        BuildRequest(host=arguments.host, keystore=arguments.keystore, debug=arguments.debug),
        env=os.environ,
        home=Path.home(),
        which=shutil.which,
        ask_password=getpass if sys.stdin.isatty() else None,
    )
    print(f"APK: {built.path}")
    print(f"Version: {built.version} (versionCode {built.version_code})")
    if arguments.debug:
        print("Testausgabe: eigene Kennung (endet auf .debug), lässt sich neben der echten App installieren.")
    return 0


def execute(arguments: Arguments) -> int:
    if arguments.command == "content-log":
        return _content_log(arguments)
    if arguments.command == "bench":
        return _bench(arguments)
    if arguments.command == "apk":
        return _apk(arguments)
    config = ComposeConfig.from_arguments(arguments.compose_file, arguments.env_file, arguments.project_name)
    if config.env_file:
        # Matches Docker Compose's own precedence for --env-file: an already
        # exported shell variable wins over the file. This only affects what
        # this CLI process prints (e.g. backend_port()); the container
        # variables themselves come from Compose's --env-file handling.
        for key, value in parse_env_file(config.env_file).items():
            os.environ.setdefault(key, value)
    runner = ComposeRunner(config)
    runner.ensure_available()

    if arguments.command == "start":
        _start(runner, build=False)
    elif arguments.command == "stop":
        runner.run(["down"])
        print("Story Game wurde gestoppt.")
    elif arguments.command == "down":
        runner.run(["down", "--volumes", "--remove-orphans"])
        print("Story Game wurde gestoppt und alle Volumes entfernt.")
    elif arguments.command == "upgrade":
        ensure_secret_key(config.repository_root)
        _start(runner, build=True)
    elif arguments.command == "restart":
        _restart(runner, arguments.services)
    elif arguments.command == "status":
        _status(runner, arguments.services)
    elif arguments.command == "logs":
        _logs(runner, arguments)
    elif arguments.command == "check":
        return _check(runner)
    elif arguments.command == "export":
        _export(runner, number=arguments.nr)
    elif arguments.command == "clean":
        _clean(runner, confirmed=arguments.yes)
    elif arguments.command == "reset-auth":
        _reset_auth(runner, confirmed=arguments.yes)
    else:  # pragma: no cover - argparse restricts this branch
        raise ComposeError(f"Unbekannter Befehl: {arguments.command}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        parsed_arguments = list(sys.argv[1:] if argv is None else argv)
        if not parsed_arguments:
            parsed_arguments = ["start"]
        namespace, extra = parser.parse_known_args(parsed_arguments)
        if namespace.command == "bench":
            # A leading option (e.g. --help) is not captured by REMAINDER; hand it on unchanged.
            namespace.bench_args = [*extra, *namespace.bench_args]
        elif extra:
            parser.error("unrecognized arguments: " + " ".join(extra))
        arguments = _arguments(namespace)
        return execute(arguments)
    except (ComposeError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Abgebrochen.", file=sys.stderr)
        return 130
