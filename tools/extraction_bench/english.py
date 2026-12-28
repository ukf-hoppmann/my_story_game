"""Englische Anweisungen für V5: Übersetzungen, Katalog-Wrapper und Abweichungs-Prüfung.

V5 ist V4 mit anderen Aufgabentexten. Ersetzt werden nur die drei Teil-Aufgaben
der geteilten Extraktion und die Beschreibung der Option ``extraction.combined``
(geht bei jedem Aufruf als Systemprompt mit). Alles andere bleibt das geladene
Paket. ``prompts/en/source.json`` hält den Fingerabdruck der deutschen Texte,
aus denen übersetzt wurde: weichen die geladenen ab, misst V5 nicht mehr nur die
Sprache.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

from story_game.application.llm import PromptPackage, PromptPackageCatalog

FOLDER = Path(__file__).parent / "prompts" / "en"
TASKS = (
    "worldstate_extraction_entities",
    "worldstate_extraction_relations",
    "worldstate_extraction_facts",
)
COMBINED = "extraction_combined"
"""Name der Beschreibung der Option ``combined`` der Kategorie ``extraction``."""


def text(name: str) -> str:
    return (FOLDER / f"{name}.md").read_text(encoding="utf-8").strip()


def fingerprint(value: str) -> str:
    return hashlib.sha256(" ".join(value.split()).encode("utf-8")).hexdigest()


def german_sources(package: PromptPackage) -> dict[str, str]:
    """Die deutschen Texte, die V5 ersetzt, je Name der Übersetzung."""

    sources = {task: package.task(task).text for task in TASKS}
    sources[COMBINED] = package.category("extraction").option("combined").description
    return sources


def stale_sources(catalog: PromptPackageCatalog, package_id: str, version: str) -> list[str]:
    """Namen der Texte, die seit der Übersetzung geändert wurden."""

    stored = json.loads((FOLDER / "source.json").read_text(encoding="utf-8"))
    current = german_sources(catalog.load(package_id, version))
    return [name for name, value in current.items() if fingerprint(value) != stored.get(name)]


class EnglishCatalog:
    """Der Katalog des Spiels, nur mit den vier übersetzten Texten."""

    def __init__(self, inner: PromptPackageCatalog) -> None:
        self._inner = inner

    def load(self, package_id: str, version: str) -> PromptPackage:
        package = self._inner.load(package_id, version)
        tasks = tuple(
            replace(task, text=text(task.id)) if task.id in TASKS else task
            for task in package.tasks
        )
        categories = tuple(
            replace(
                category,
                options=tuple(
                    replace(option, description=text(COMBINED)) if option.id == "combined" else option
                    for option in category.options
                ),
            )
            if category.id == "extraction"
            else category
            for category in package.categories
        )
        return replace(package, tasks=tasks, categories=categories)
