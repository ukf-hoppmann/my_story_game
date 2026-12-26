"""``story-starter export``: one story with its history, logs and settings as a ZIP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import textwrap
from typing import Callable, Sequence
from uuid import UUID, uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from .compose import ComposeError, ComposeRunner

GLOBAL_TABLES = (
    "system_prompts",
    "llm_task_settings",
    "active_prompt_set",
    "world_tracking_setting",
    "turn_schedule_setting",
)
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


def _moment(value: datetime) -> str:
    return value.astimezone().strftime("%d.%m. %H:%M")


def _cell(text: str, width: int) -> list[str]:
    """The text as at most two lines of the column width."""

    return textwrap.wrap(" ".join(text.split()), width, max_lines=2, placeholder=" …") or [""]


def format_runs(runs: Sequence[RunSummary], *, width: int = 120) -> str:
    """One table row per story; the two text columns share what the width leaves."""

    headers = ["Nr", "Name", "Status", "Züge", "Gespielt", "Anfang", "Letzte Eingabe"]
    name = min(25, max([len(headers[1]), *(len(run.name) for run in runs)]))
    widths = [max(2, len(str(len(runs)))), name, 9, 4, 12]
    borders = 3 * len(headers) + 1
    text = max(14, (width - sum(widths) - borders) // 2)
    widths += [text, text]

    def line(left: str, middle: str, right: str) -> str:
        return left + middle.join("─" * (w + 2) for w in widths) + right

    def row(values: Sequence[str]) -> list[str]:
        cells = [_cell(value, w) for value, w in zip(values, widths)]
        return [
            "│"
            + "│".join(
                f" {cell[i] if i < len(cell) else '':<{w}} " for cell, w in zip(cells, widths)
            )
            + "│"
            for i in range(max(len(cell) for cell in cells))
        ]

    lines = [line("┌", "┬", "┐"), *row(headers)]
    for number, run in enumerate(runs, start=1):
        values = [str(number), run.name, run.status, str(run.turns), _moment(run.updated_at)]
        values += [run.start_prompt or "–", run.last_input or "–"]
        lines += [line("├", "┼", "┤"), *row(values)]
    lines.append(line("└", "┴", "┘"))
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
    """Write the ZIP below ``Backend/logs/exports/`` and return its path."""

    root = runner.config.repository_root
    tables = _read_tables(runner, run.run_id)
    slug = re.sub(r"[^\w]+", "-", run.name).strip("-")[:40] or "story"
    target = root / "Backend" / "logs" / "exports" / f"{slug}-{now:%Y%m%d-%H%M%S}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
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
