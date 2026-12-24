"""``story-starter export``: one story with its history, logs and settings as a ZIP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
from typing import Callable, Sequence
from uuid import UUID, uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from .compose import ComposeError, ComposeRunner

GLOBAL_TABLES = ("system_prompts", "llm_task_settings", "active_prompt_set", "world_tracking_setting")
"""Tables without a run_id whose rows apply to every story."""

IDENTITY_COLUMNS = frozenset({"issuer", "subject", "created_by", "updated_by"})
"""Player identities; exported only as a stable pseudonym, so rows stay joinable."""

EXCLUDED_COLUMNS = frozenset({("scene_images", "image")})

_PSQL = 'exec psql -X -q -A -t -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'

_RUNS_QUERY = """
SELECT coalesce(json_agg(row_to_json(runs) ORDER BY runs.updated_at DESC), '[]')
FROM (
    SELECT r.run_id, r.name, r.status, r.created_at, r.updated_at,
        (SELECT count(*) FROM story_turns t
          WHERE t.run_id = r.run_id AND t.archived_at IS NULL) AS turns,
        (SELECT m.initialization_prompt FROM story_state_metadata m
          WHERE m.run_id = r.run_id AND m.revision = r.current_revision) AS start_prompt,
        (SELECT t.player_input FROM story_turns t
          WHERE t.run_id = r.run_id AND t.archived_at IS NULL
          ORDER BY t.sequence DESC LIMIT 1) AS last_input
    FROM game_runs r
) AS runs;
"""

_COLUMNS_QUERY = """
SELECT json_agg(json_build_array(table_name, column_name) ORDER BY table_name, ordinal_position)
FROM information_schema.columns WHERE table_schema = 'public';
"""


@dataclass(frozen=True)
class RunSummary:
    """What the user needs to recognise one story among equally named ones."""

    run_id: str
    name: str
    status: str
    turns: int
    created_at: datetime
    updated_at: datetime
    start_prompt: str | None
    last_input: str | None

    @classmethod
    def from_row(cls, row: dict) -> "RunSummary":
        return cls(
            run_id=str(UUID(row["run_id"])),
            name=row["name"],
            status=row["status"],
            turns=row["turns"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            start_prompt=row["start_prompt"],
            last_input=row["last_input"],
        )


def _psql(runner: ComposeRunner, script: str) -> str:
    result = runner.run(
        ["exec", "-T", "postgres", "sh", "-c", _PSQL], capture_output=True, input=script
    )
    return result.stdout


def list_runs(runner: ComposeRunner) -> list[RunSummary]:
    """All stories, most recently played first."""

    return [RunSummary.from_row(row) for row in json.loads(_psql(runner, _RUNS_QUERY))]


def _preview(text: str, width: int = 70) -> str:
    line = " ".join(text.split())
    return line if len(line) <= width else line[: width - 1] + "…"


def _moment(value: datetime) -> str:
    return value.astimezone().strftime("%d.%m.%y %H:%M")


def format_runs(runs: Sequence[RunSummary]) -> str:
    lines = [f"{'Nr':>4}  {'Name':<30}  {'Status':<9}  {'Züge':>4}  {'angelegt':<14}  zuletzt gespielt"]
    for number, run in enumerate(runs, start=1):
        lines.append(
            f"{number:>4}  {_preview(run.name, 30):<30}  {run.status:<9}  {run.turns:>4}  "
            f"{_moment(run.created_at):<14}  {_moment(run.updated_at)}"
        )
        if run.start_prompt:
            lines.append(f'      Start:   "{_preview(run.start_prompt)}"')
        if run.last_input:
            lines.append(f'      Zuletzt: "{_preview(run.last_input)}"')
    return "\n".join(lines)


def select_run(
    runs: Sequence[RunSummary], number: int | None, *, ask: Callable[[str], str] | None
) -> RunSummary:
    """Pick by list number; without one ask, where an empty answer means the first."""

    if number is None:
        if ask is None:
            raise ComposeError("export benötigt in nicht-interaktiven Aufrufen die Option --nr.")
        answer = ask("Welche Story exportieren? [1]: ").strip() or "1"
        number = int(answer) if answer.isdecimal() else 0
    if not 1 <= number <= len(runs):
        raise ComposeError(f"Ungültige Nummer, möglich sind 1 bis {len(runs)}.")
    return runs[number - 1]


def _column(name: str) -> str:
    quoted = f'"{name}"'
    if name not in IDENTITY_COLUMNS:
        return quoted
    return f"CASE WHEN {quoted} IS NOT NULL THEN 'p-' || left(md5({quoted}), 10) END AS {quoted}"


def _read_tables(runner: ComposeRunner, run_id: str) -> dict[str, str]:
    """CSV per table, all read from one database snapshot."""

    columns: dict[str, list[str]] = {}
    for table, column in json.loads(_psql(runner, _COLUMNS_QUERY)):
        columns.setdefault(table, []).append(column)
    tables = [t for t, names in columns.items() if "run_id" in names or t in GLOBAL_TABLES]

    marker = f"--export-{uuid4().hex}--"
    script = ["BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;"]
    for table in tables:
        selected = ", ".join(
            _column(name) for name in columns[table] if (table, name) not in EXCLUDED_COLUMNS
        )
        condition = f" WHERE run_id = '{run_id}'" if "run_id" in columns[table] else ""
        script.append(f"\\echo {marker}{table}")
        script.append(
            f'COPY (SELECT {selected} FROM "{table}"{condition}) TO STDOUT WITH (FORMAT csv, HEADER true);'
        )
    script.append("COMMIT;")

    output = _psql(runner, "\n".join(script) + "\n")
    result: dict[str, str] = {}
    for block in output.split(marker)[1:]:
        table, _, rows = block.partition("\n")
        result[table] = rows
    if set(result) != set(tables):
        raise ComposeError("Der Datenbank-Export ist unvollständig.")
    return result


def export_run(runner: ComposeRunner, run: RunSummary, *, now: datetime) -> Path:
    """Write the ZIP below ``exports/`` and return its path."""

    root = runner.config.repository_root
    tables = _read_tables(runner, run.run_id)
    slug = re.sub(r"[^\w]+", "-", run.name).strip("-")[:40] or "story"
    target = root / "exports" / f"{slug}-{now:%Y%m%d-%H%M%S}.zip"
    target.parent.mkdir(exist_ok=True)
    info = {"run_id": run.run_id, "name": run.name, "exported_at": now.isoformat(timespec="seconds")}

    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("info.json", json.dumps(info, ensure_ascii=False, indent=2))
        for table, rows in tables.items():
            archive.writestr(f"db/{table}.csv", rows)
        for log in sorted((root / "Backend" / "logs").glob("story-game*")):
            archive.write(log, f"logs/{log.name}")
        config = root / "Backend" / "configs" / "app.toml"
        if config.is_file():
            archive.write(config, "config/app.toml")
    return target
