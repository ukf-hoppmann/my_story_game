"""Small, shell-free adapter around Docker Compose."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
from typing import Sequence


KNOWN_SERVICES = ("backend", "postgres", "frontend", "nginx", "keycloak")
SERVICE_CHOICES = ("all", *KNOWN_SERVICES)

DEFAULT_ENV_FILE = Path("configs") / "docker" / "docker.env"
"""The project-owned Compose env file, used when --env-file is not given.

Docker Compose never loads this on its own — only a plain ``.env`` file next
to the compose file is picked up automatically, and this repository's
compose file has none. Without this default, editing
``configs/docker/docker.env`` (e.g. to move the frontend off a port already
used by another project) silently has no effect until someone remembers to
pass ``--env-file`` by hand.
"""


class ComposeError(RuntimeError):
    """Raised when Docker Compose cannot be invoked successfully."""


@dataclass(frozen=True)
class ComposeConfig:
    """Resolved paths and optional Compose project settings."""

    repository_root: Path
    compose_file: Path
    env_file: Path | None = None
    project_name: str | None = None

    @classmethod
    def from_arguments(
        cls, compose_file: str | None, env_file: str | None, project_name: str | None
    ) -> "ComposeConfig":
        repository_root = Path(__file__).resolve().parents[2]
        resolved_compose_file = Path(compose_file or repository_root / "compose.yaml")
        if not resolved_compose_file.is_absolute():
            resolved_compose_file = (Path.cwd() / resolved_compose_file).resolve()
        else:
            resolved_compose_file = resolved_compose_file.resolve()

        resolved_env_file = None
        if env_file:
            resolved_env_file = Path(env_file)
            if not resolved_env_file.is_absolute():
                resolved_env_file = (Path.cwd() / resolved_env_file).resolve()
            else:
                resolved_env_file = resolved_env_file.resolve()
        else:
            default_env_file = repository_root / DEFAULT_ENV_FILE
            if default_env_file.is_file():
                resolved_env_file = default_env_file

        return cls(repository_root, resolved_compose_file, resolved_env_file, project_name)


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse simple ``KEY=VALUE`` lines, ignoring blank lines and comments."""

    values: dict[str, str] = {}
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, separator, value = stripped.partition("=")
        if not separator:
            continue
        values[key.strip()] = value.strip()
    return values


def resolve_services(services: Sequence[str]) -> tuple[str, ...]:
    """Resolve optional service arguments, defaulting to the complete stack."""

    selected = tuple(services)
    if not selected or "all" in selected:
        if selected and selected != ("all",):
            raise ComposeError("'all' darf nicht mit einem einzelnen Service kombiniert werden.")
        return KNOWN_SERVICES
    return selected


class ComposeRunner:
    """Execute Docker Compose with explicit argument arrays and repository cwd."""

    def __init__(self, config: ComposeConfig) -> None:
        self.config = config

    def _command(self, arguments: Sequence[str]) -> list[str]:
        command = ["docker", "compose"]
        if self.config.env_file:
            command.extend(["--env-file", str(self.config.env_file)])
        if self.config.project_name:
            command.extend(["--project-name", self.config.project_name])
        command.extend(["--file", str(self.config.compose_file)])
        command.extend(arguments)
        return command

    def run(
        self,
        arguments: Sequence[str],
        *,
        capture_output: bool = False,
        input: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        if not self.config.compose_file.is_file():
            raise ComposeError(f"Compose-Datei fehlt: {self.config.compose_file}")
        try:
            result = subprocess.run(
                self._command(arguments),
                cwd=self.config.repository_root,
                env=os.environ.copy(),
                check=False,
                text=True,
                encoding="utf-8",
                capture_output=capture_output,
                input=input,
            )
        except FileNotFoundError as error:
            raise ComposeError("Docker wurde nicht gefunden.") from error
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            suffix = f": {detail}" if detail else ""
            raise ComposeError(
                f"Docker Compose fehlgeschlagen (Exit-Code {result.returncode}){suffix}"
            )
        return result

    def volume_name(self, volume: str) -> str:
        """Resolve a Compose volume key to its real (project-prefixed) Docker name."""

        result = self.run(["config", "--format", "json"], capture_output=True)
        try:
            return str(json.loads(result.stdout)["volumes"][volume]["name"])
        except (ValueError, KeyError, TypeError) as error:
            raise ComposeError(f"Volume nicht in der Compose-Konfiguration gefunden: {volume}") from error

    def remove_volume(self, name: str) -> None:
        """Remove a Docker volume; a volume that does not exist is not an error."""

        try:
            result = subprocess.run(
                ["docker", "volume", "rm", name],
                cwd=self.config.repository_root,
                env=os.environ.copy(),
                check=False,
                text=True,
                capture_output=True,
            )
        except FileNotFoundError as error:
            raise ComposeError("Docker wurde nicht gefunden.") from error
        detail = (result.stderr or result.stdout or "").strip()
        if result.returncode != 0 and "no such volume" not in detail.lower():
            raise ComposeError(f"Volume konnte nicht entfernt werden ({name}): {detail}")

    def ensure_available(self) -> None:
        """Fail early with a focused message when Docker Compose is unavailable."""

        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                cwd=self.config.repository_root,
                env=os.environ.copy(),
                check=False,
                text=True,
                capture_output=True,
            )
        except FileNotFoundError as error:
            raise ComposeError("Docker wurde nicht gefunden.") from error
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            suffix = f": {detail}" if detail else ""
            raise ComposeError(f"Docker Compose ist nicht verfügbar{suffix}")
