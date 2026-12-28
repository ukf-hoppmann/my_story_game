"""Befehle ``list``, ``run``, ``report`` und ``compare`` (siehe docs/tools/extraction-bench.md)."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .bench import run_bench
from .compare import render_comparison
from .model import REASONING_LEVELS, ReasoningChoice
from .report import render
from .turns import load_turns, select_turns
from .variants import Services, variants_from
from .world import WorldSource

LOGS = Path("Backend/logs")
DEFAULT_CONTENT = LOGS / "story-game.content.jsonl"
DEFAULT_ANALYSIS = LOGS / "story-game.debug.jsonl"
DEFAULT_BENCH = LOGS / "bench" / "bench.jsonl"
DEFAULT_LLM_CONFIG = Path("Backend/configs/llm.toml")


@dataclass(slots=True)
class Dependencies:
    """Was ``run`` von außen braucht; Tests setzen Doppel ein."""

    world: Callable[[argparse.Namespace], WorldSource]
    services: Callable[[argparse.Namespace, WorldSource], Services]
    generation: Callable[[Services], dict[str, Any]]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tools.extraction_bench",
        description="Extraktionsvarianten auf gespeicherten Zügen vergleichen (nur lesend gegen die Spielwelt).",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def sources(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--content", type=Path, default=DEFAULT_CONTENT, help="Inhaltsdatei des Spiels")
        sub.add_argument("--analysis", type=Path, default=DEFAULT_ANALYSIS, help="Analysedatei des Spiels")
        pick = sub.add_mutually_exclusive_group()
        pick.add_argument("--last", type=int, help="nur die letzten (neuesten) N Züge")
        pick.add_argument("--first", type=int, help="nur die ersten (ältesten) N Züge")
        sub.add_argument("--run-id", help="nur Züge dieses Laufs (Anfang der ID genügt)")
        sub.add_argument("--input-id", help="nur diese Eingabe (Anfang der ID genügt)")
        sub.add_argument(
            "--content-id",
            help="nur dieser Versuch (Spalte „Versuch“ in list; Anfang der ID genügt)",
        )

    listing = commands.add_parser("list", help="gespeicherte Züge anzeigen")
    sources(listing)

    run = commands.add_parser("run", help="Varianten auf gespeicherten Zügen nachspielen")
    sources(run)
    run.add_argument("--variants", default="V0", help="z. B. V0 oder V0,V1 (Standard: V0)")
    run.add_argument("--repeat", type=int, default=2, help="Wiederholungen je Zug und Variante (Standard 2)")
    run.add_argument("--max-tokens", type=int, help="Token-Limit statt des Wertes im Spiel (z. B. 8192)")
    run.add_argument("--bench", type=Path, default=DEFAULT_BENCH, help="Benchmark-Datei (textfrei)")
    run.add_argument("--dsn", help="PostgreSQL-DSN (Standard: STORY_GAME_POSTGRES_DSN)")
    run.add_argument("--llm-config", type=Path, default=DEFAULT_LLM_CONFIG)
    run.add_argument("--lmstudio-url", help="Basis-URL von LM Studio statt der aus llm.toml")
    for flag, what in (
        ("--reasoning", "alle Modellaufrufe"),
        ("--reasoning-events", "V3 Schritt 1 (Ereignisse); vor --reasoning"),
        ("--reasoning-extraction", "die Zuordnung (V0–V2, V3 Schritt 2); vor --reasoning"),
    ):
        run.add_argument(
            flag, choices=REASONING_LEVELS,
            help=f"Denken für {what}: sendet reasoning_effort (ohne Angabe: wie im Spiel)",
        )
    run.add_argument(
        "--matrix", action="store_true",
        help="Denk-Kombinationen je Variante durchmessen (V0–V2: an, none, low; "
        "V3: an/an, none/none, none/low, none/an); nicht mit --reasoning…",
    )
    run.add_argument(
        "--timeout", type=float, help="Wartezeit je Modellaufruf in Sekunden statt der aus llm.toml (z. B. 1800)"
    )

    report = commands.add_parser("report", help="Benchmarks auswerten")
    report.add_argument("--bench", type=Path, default=DEFAULT_BENCH)
    report.add_argument("--format", choices=("text", "markdown"), default="text")
    report.add_argument("-o", "--output", type=Path, help="Ausgabe in Datei statt auf den Bildschirm")

    compare = commands.add_parser(
        "compare", help="Vorschläge zweier Varianten zum Lesen nebeneinander (enthält Spieltexte)"
    )
    compare.add_argument("--variants", required=True, help="zwei Varianten, z. B. V4,V5")
    compare.add_argument("--bench", type=Path, default=DEFAULT_BENCH)
    compare.add_argument(
        "-o", "--output", type=Path,
        help="Zieldatei (Standard: compare-<A>-<B>.md neben der Benchmark-Datei)",
    )
    return parser


def reasoning_of(args: argparse.Namespace) -> ReasoningChoice | None:
    choice = ReasoningChoice(args.reasoning, args.reasoning_events, args.reasoning_extraction)
    return None if choice == ReasoningChoice() else choice


def content_path_for(bench: Path) -> Path:
    return bench.with_name(bench.stem + ".content" + bench.suffix)


def command_list(args: argparse.Namespace, out: Any) -> int:
    turns = select_turns(
        load_turns(args.content, args.analysis),
        last=args.last, first=args.first, run_id=args.run_id, input_id=args.input_id,
        content_id=args.content_id,
    )
    if not turns:
        print(f"Keine Züge in {args.content} gefunden.", file=out)
        return 1
    print("Zeit                 Lauf      Eingabe   Versuch   Zeichen  Basisrevision", file=out)
    for turn in turns:
        revision = "–" if turn.base_revision is None else str(turn.base_revision)
        note = "  (geschätzt bei run)" if turn.base_revision is None else ""
        print(
            f"{turn.timestamp:%Y-%m-%d %H:%M:%S}  {turn.run_id[:8]}  {turn.input_id[:8]}  {turn.content_id[:8]}  "
            f"{len(turn.narration):7d}  {revision}{note}",
            file=out,
        )
    print(f"{len(turns)} Züge", file=out)
    return 0


def command_run(args: argparse.Namespace, deps: Dependencies, out: Any) -> int:
    try:
        variants = variants_from(args.variants)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if (
        args.repeat < 1
        or (args.max_tokens is not None and args.max_tokens < 1)
        or (args.timeout is not None and args.timeout <= 0)
    ):
        print("--repeat, --max-tokens und --timeout müssen positiv sein.", file=sys.stderr)
        return 2
    if args.matrix and reasoning_of(args) is not None:
        print("--matrix legt die Denk-Einstellungen selbst fest; --reasoning… weglassen.", file=sys.stderr)
        return 2
    turns = select_turns(
        load_turns(args.content, args.analysis),
        last=args.last, first=args.first, run_id=args.run_id, input_id=args.input_id,
        content_id=args.content_id,
    )
    if not turns:
        print(f"Keine Züge in {args.content} gefunden.", file=sys.stderr)
        return 1
    world = deps.world(args)
    services = deps.services(args, world)
    generation = deps.generation(services)
    try:
        written = run_bench(
            turns, variants,
            repeat=args.repeat, limit=args.max_tokens, reasoning=reasoning_of(args),
            matrix=args.matrix, world=world,
            services_for=lambda: services, generation_of=lambda: generation,
            bench_path=args.bench, content_path=content_path_for(args.bench),
            out=out,
        )
    except KeyboardInterrupt:
        print("\nAbgebrochen; geschriebene Läufe bleiben gültig, `run` setzt fort.", file=sys.stderr)
        return 130
    print(f"{written} Läufe geschrieben nach {args.bench}", file=out)
    return 0


def command_report(args: argparse.Namespace, out: Any) -> int:
    text = render(args.bench, args.format)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"Report nach {args.output} geschrieben", file=out)
    else:
        print(text, end="", file=out)
    return 0


def command_compare(args: argparse.Namespace, out: Any) -> int:
    try:
        variants = variants_from(args.variants)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if len(variants) != 2:
        print("compare braucht genau zwei Varianten, z. B. --variants V4,V5.", file=sys.stderr)
        return 2
    left, right = (variant.id for variant in variants)
    text = render_comparison(args.bench, content_path_for(args.bench), (left, right))
    if text is None:
        print(f"Keine Läufe von {left} oder {right} in {args.bench}.", file=sys.stderr)
        return 1
    target = args.output or args.bench.with_name(f"compare-{left}-{right}.md")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"Gegenüberstellung nach {target} geschrieben (enthält Spieltexte)", file=out)
    return 0


def real_dependencies() -> Dependencies:
    def world(args: argparse.Namespace) -> WorldSource:
        from .world import PostgresWorldSource

        dsn = args.dsn or os.environ.get("STORY_GAME_POSTGRES_DSN")
        if not dsn:
            raise SystemExit(
                "Kein DSN: STORY_GAME_POSTGRES_DSN setzen oder --dsn angeben "
                "(Compose stellt Postgres auf Port 5433 bereit)."
            )
        return PostgresWorldSource(dsn)

    def services(args: argparse.Namespace, source: WorldSource) -> Services:
        from story_game.application.model_settings.resolver import ManagedGenerationConfigurationResolver
        from story_game.infrastructure.configuration.model_settings import TomlModelSettingsSource
        from story_game.infrastructure.persistence.postgres.model_settings_store import (
            PostgresModelSettingsStore,
        )

        from .model import LimitedResolver, build_runner
        from .world import PostgresWorldSource

        assert isinstance(source, PostgresWorldSource)
        resolver = ManagedGenerationConfigurationResolver(
            PostgresModelSettingsStore(source.connections),
            TomlModelSettingsSource(args.llm_config),
        )
        runner, _ = build_runner(
            args.llm_config, lmstudio_url=args.lmstudio_url, timeout_seconds=args.timeout,
            reasoning=reasoning_of(args),
        )
        return Services(source.prompt_catalog(), LimitedResolver(resolver, args.max_tokens), runner)

    def generation(services: Services) -> dict[str, Any]:
        from story_game.application.contracts import Failure
        from story_game.application.llm import GenerationTask

        resolved = services.resolver.resolve(GenerationTask.EXTRACTION)
        if isinstance(resolved, Failure):
            raise SystemExit(f"Modelleinstellung nicht auflösbar: {resolved.error.message}")
        selection, options = resolved.data.model_selection, resolved.data.generation_options
        return {
            "provider": selection.provider_id,
            "model": selection.model_id,
            "temperature": options.temperature,
            "max_tokens": options.max_output_tokens,
        }

    return Dependencies(world, services, generation)


def main(
    argv: Sequence[str] | None = None,
    *,
    dependencies: Dependencies | None = None,
    out: Any = None,
) -> int:
    args = build_parser().parse_args(argv)
    out = out or sys.stdout
    if args.command == "list":
        return command_list(args, out)
    if args.command == "report":
        return command_report(args, out)
    if args.command == "compare":
        return command_compare(args, out)
    return command_run(args, dependencies or real_dependencies(), out)
