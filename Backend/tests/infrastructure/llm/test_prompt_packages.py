from __future__ import annotations

import re
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import (
    GenerationOptions,
    InitialWorldExtractionRequest,
    InvalidPromptPackageError,
    PromptCategoryNotFoundError,
    PromptDirectiveNotFoundError,
    PromptOptionNotFoundError,
    PromptPackageNotFoundError,
    PromptTaskNotFoundError,
    TurnExtractionRequest,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.llm.openai_compatible import (
    initial_extraction_wire,
    turn_extraction_wire,
)


REPOSITORY_ROOT = Path(__file__).parents[3]
PROMPT_ROOT = REPOSITORY_ROOT / "prompts"
CATEGORY_IDS = (
    "genre",
    "tone",
    "prose_style",
    "perspective",
    "pacing",
    "length",
    "control_mode",
    "player_agency",
    "consequence",
    "challenge",
    "extraction",
    "content_profile",
)


def test_loads_all_categories_defaults_and_non_selectable_boundary_directive() -> None:
    package = FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1")

    assert {task.id for task in package.tasks} == {
        "story_initialization",
        "story_generation",
        "story_summary",
        "scene_image_prompt",
        "scene_image_prompt_tags",
        "scene_image_prompt_compact",
        "worldstate_initialization",
        "worldstate_extraction",
        "worldstate_extraction_entities",
        "worldstate_extraction_relations",
        "worldstate_extraction_facts",
    }
    assert {category.id for category in package.categories} == set(CATEGORY_IDS)
    assert {category.id: category.default_option_id for category in package.categories} == {
        "genre": "dark_fantasy",
        "tone": "balanced",
        "prose_style": "balanced",
        "perspective": "third_person_limited",
        "pacing": "balanced",
        "length": "standard",
        "control_mode": "player",
        "player_agency": "strict",
        "consequence": "balanced",
        "challenge": "balanced",
        "extraction": "combined",
        "content_profile": "teen",
    }
    assert package.category("genre").option("steam_punk").description
    romance = package.category("genre").option("romance")
    assert "erwachsen" in romance.description
    assert romance.image_style
    assert package.category("extraction").options[0].id == "combined"
    assert package.directive("narrative_boundaries").selectable is False
    assert package.directive("narrative_boundaries").text
    assert package.directive("narrative_boundaries").tasks == (
        "story_generation",
        "story_initialization",
    )
    assert {directive.id for directive in package.directives_for("story_generation")} == {
        "narrative_boundaries",
        "npc_agency",
        "genre_plot_variation",
    }
    assert {directive.id for directive in package.directives_for("worldstate_extraction")} == set()
    assert all(task.text for task in package.tasks)
    assert all(
        option.description
        for category in package.categories
        for option in category.options
    )


def _schema_names(node: object) -> set[str]:
    """Property names and enum values anywhere in a JSON schema."""
    names: set[str] = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "properties":
                names.update(value)
            elif key == "enum":
                names.update(item for item in value if isinstance(item, str))
            names |= _schema_names(value)
    elif isinstance(node, list):
        for value in node:
            names |= _schema_names(value)
    return names


def _turn_extraction_schema() -> object:
    call = LLMGenerationCall(
        model_selection=ModelSelection("groq", "model"),
        generation_options=GenerationOptions(temperature=0.1),
        request=TurnExtractionRequest(
            system_prompts=("prompt",),
            world_state="world",
            narration="narration",
            language="de",
        ),
    )
    return turn_extraction_wire.build_request(call).response_format.schema


def _initial_extraction_schema() -> object:
    call = LLMGenerationCall(
        model_selection=ModelSelection("groq", "model"),
        generation_options=GenerationOptions(temperature=0.1),
        request=InitialWorldExtractionRequest(
            system_prompts=("prompt",),
            opening_narration="narration",
            language="de",
            perspective="third_person_limited",
            control_mode="player",
        ),
    )
    return initial_extraction_wire.build_request(call).response_format.schema


@pytest.mark.parametrize(
    ("task_id", "schema_of"),
    [
        ("worldstate_extraction", _turn_extraction_schema),
        ("worldstate_initialization", _initial_extraction_schema),
    ],
)
def test_extraction_task_text_names_only_fields_of_its_response_schema(
    task_id: str, schema_of: Callable[[], object]
) -> None:
    text = FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1").task(task_id).text

    mentioned = set(re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", text))

    assert mentioned - _schema_names(schema_of()) == set()


def test_summary_task_is_not_present() -> None:
    package = FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1")

    with pytest.raises(PromptTaskNotFoundError):
        package.task("summary")


@pytest.mark.parametrize(
    ("package_id", "version"),
    [("missing", "1"), ("story.base", "2"), ("../story.base", "1"), ("story.base", "../1")],
)
def test_missing_or_unsafe_package_reference_is_not_treated_as_a_valid_package(
    package_id: str, version: str
) -> None:
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)

    expected = InvalidPromptPackageError if "/" in package_id or "/" in version else PromptPackageNotFoundError
    with pytest.raises(expected):
        catalog.load(package_id, version)


@pytest.mark.parametrize(
    "variant",
    [
        "malformed",
        "identity",
        "wrong_type",
        "empty_text",
        "unknown_field",
        "missing_options",
        "invalid_default",
        "duplicate_task",
        "duplicate_category",
        "duplicate_option",
        "duplicate_directive",
        "unknown_directive_task",
        "empty_directive_tasks",
    ],
)
def test_invalid_package_variants_fail_closed(tmp_path: Path, variant: str) -> None:
    path = tmp_path / "prompts" / "story.base" / "1.toml"
    path.parent.mkdir(parents=True)
    path.write_text(_synthetic_package(variant), encoding="utf-8")

    with pytest.raises(InvalidPromptPackageError):
        FilePromptPackageCatalog(tmp_path / "prompts").load("story.base", "1")


def _synthetic_package(variant: str) -> str:
    if variant == "malformed":
        return "[package\nid = 'story.base'"

    package_id = "wrong" if variant == "identity" else "story.base"
    version = "wrong" if variant == "identity" else "1"
    version_value = "1" if variant != "wrong_type" else "1"
    lines = [
        "[package]",
        f'id = "{package_id}"',
        "version = 1" if variant == "wrong_type" else f'version = {version!r}',
        "",
    ]
    if variant == "unknown_field":
        lines.append("unexpected = true")
        lines.append("")
    lines.extend(
        [
            "[[tasks]]",
            'id = "story_initialization"',
            'text = "initialization"',
            "",
            "[[tasks]]",
            'id = "story_generation"',
            f'text = {"" if variant == "empty_text" else "story"!r}',
            "",
            "[[tasks]]",
            'id = "story_summary"',
            'text = "summary"',
            "",
            "[[tasks]]",
            'id = "scene_image_prompt"',
            'text = "image prompt"',
            "",
            "[[tasks]]",
            'id = "scene_image_prompt_tags"',
            'text = "image tags prompt"',
            "",
            "[[tasks]]",
            'id = "scene_image_prompt_compact"',
            'text = "compact image prompt"',
            "",
            "[[tasks]]",
            'id = "worldstate_initialization"',
            'text = "initial extract"',
            "",
            "[[tasks]]",
            f'id = {"story_generation" if variant == "duplicate_task" else "worldstate_extraction"!r}',
            'text = "extract"',
            "",
        ]
    )
    for index, category_id in enumerate(CATEGORY_IDS):
        effective_id = "genre" if variant == "duplicate_category" and index == 1 else category_id
        lines.extend(
            [
                "[[categories]]",
                f'id = {effective_id!r}',
                f'default = {"missing" if variant == "invalid_default" and index == 0 else "default"!r}',
            ]
        )
        if not (variant == "missing_options" and index == 0):
            lines.extend(
                [
                    "",
                "[[categories.options]]",
                f'id = {"default" if variant == "duplicate_option" and index == 0 else "default"!r}',
                'description = "selection"',
            ]
        )
            if variant == "duplicate_option" and index == 0:
                lines.extend(
                    [
                        "",
                        "[[categories.options]]",
                        'id = "default"',
                        'description = "again"',
                    ]
                )
        lines.append("")
    if variant == "empty_directive_tasks":
        directive_tasks = "[]"
    elif variant == "unknown_directive_task":
        directive_tasks = '["not_a_task"]'
    else:
        directive_tasks = '["story_generation"]'
    lines.extend(
        [
            "[[directives]]",
            f'id = {"narrative_boundaries" if variant != "duplicate_directive" else "same"!r}',
            'selectable = false',
            f'tasks = {directive_tasks}',
            'text = "boundaries"',
        ]
    )
    if variant == "duplicate_directive":
        lines.extend(
            [
                "",
                "[[directives]]",
                'id = "same"',
                "selectable = false",
                'tasks = ["story_generation"]',
                'text = "again"',
            ]
        )
    return "\n".join(lines) + "\n"


def test_references_list_every_package_version_file_in_the_root(tmp_path: Path) -> None:
    (tmp_path / "pkg.a").mkdir()
    (tmp_path / "pkg.a" / "1.toml").write_text("", encoding="utf-8")
    (tmp_path / "pkg.a" / "2.toml").write_text("", encoding="utf-8")
    (tmp_path / "pkg.b").mkdir()
    (tmp_path / "pkg.b" / "1.toml").write_text("", encoding="utf-8")
    (tmp_path / "pkg.b" / "notes.txt").write_text("", encoding="utf-8")
    (tmp_path / "stray.toml").write_text("", encoding="utf-8")

    references = FilePromptPackageCatalog(tmp_path).references()

    assert [(r.package_id, r.package_version) for r in references] == [
        ("pkg.a", "1"),
        ("pkg.a", "2"),
        ("pkg.b", "1"),
    ]


def test_references_of_a_missing_root_are_empty(tmp_path: Path) -> None:
    assert FilePromptPackageCatalog(tmp_path / "missing").references() == ()


SCENE_SENTENCE = (
    "scene benennt die Orte, an denen der Zug spielt, wichtigster zuerst – "
    "nur Orte, niemals Figuren oder Gegenstände."
)


@pytest.mark.parametrize(
    "source",
    [PROMPT_ROOT / "story.base" / "1.toml", *sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml"))],
    ids=lambda path: path.name,
)
def test_turn_extraction_prompt_limits_scene_to_locations(source: Path, tmp_path: Path) -> None:
    (tmp_path / "story.base").mkdir()
    (tmp_path / "story.base" / "1.toml").write_text(
        source.read_text(encoding="utf-8"), encoding="utf-8"
    )

    text = FilePromptPackageCatalog(tmp_path).load("story.base", "1").task(
        "worldstate_extraction"
    ).text

    assert SCENE_SENTENCE in " ".join(text.split())


@pytest.mark.parametrize(
    "source",
    [PROMPT_ROOT / "story.base" / "1.toml", *sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml"))],
    ids=lambda path: path.name,
)
@pytest.mark.parametrize("task_id", ["worldstate_initialization", "worldstate_extraction"])
def test_extraction_prompts_filter_by_relevance(
    source: Path, task_id: str, tmp_path: Path
) -> None:
    """Extraction keeps only what stays relevant and no body parts as items."""
    (tmp_path / "story.base").mkdir()
    (tmp_path / "story.base" / "1.toml").write_text(
        source.read_text(encoding="utf-8"), encoding="utf-8"
    )

    text = " ".join(
        FilePromptPackageCatalog(tmp_path).load("story.base", "1").task(task_id).text.split()
    )

    assert "Relevanz-Filter" in text
    assert "in drei Zügen noch brauchen" in text
    assert "Körperteile" in text
    assert "Haut, Haar, Schlüsselbein" in text


@pytest.mark.parametrize(
    "source",
    [PROMPT_ROOT / "story.base" / "1.toml", *sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml"))],
    ids=lambda path: path.name,
)
def test_turn_extraction_prompt_regulates_losing_items(source: Path, tmp_path: Path) -> None:
    """Handing over, putting down and using up an item each have their own rule."""
    (tmp_path / "story.base").mkdir()
    (tmp_path / "story.base" / "1.toml").write_text(
        source.read_text(encoding="utf-8"), encoding="utf-8"
    )

    text = " ".join(
        FilePromptPackageCatalog(tmp_path).load("story.base", "1").task("worldstate_extraction").text.split()
    )

    assert "weitergegeben" in text and "abgelegt" in text
    assert "located_in-Beziehung auf den Ort" in text
    assert "deactivated_entities" in text
    assert "verbraucht oder zerstört" in text


EXTRACTION_TASKS = (
    "worldstate_extraction",
    "worldstate_extraction_entities",
    "worldstate_extraction_relations",
    "worldstate_extraction_facts",
)

PROMPT_SOURCES = [
    PROMPT_ROOT / "story.base" / "1.toml",
    *sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml")),
]


def _task_texts(source: Path) -> dict[str, str]:
    tasks = tomllib.loads(source.read_text(encoding="utf-8"))["tasks"]
    return {item["id"]: item["text"] for item in tasks}


@pytest.mark.parametrize("task_id", EXTRACTION_TASKS)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_turn_extraction_prompts_explain_the_register(source: Path, task_id: str) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert (
        "Der Abschnitt [register] nennt alles, was es schon gibt" in text
    )
    assert (
        "Bevor du etwas für neu hältst, sieh dort nach und sprich Vorhandenes "
        "über sein Handle an, auch wenn die Erzählung es anders nennt." in text
    )
    assert "im Ausschnitt fehlt" not in text
    if "Immer anlegen" in text:
        assert "sofern noch nicht im [register] vorhanden" in text


@pytest.mark.parametrize("source", PROMPT_SOURCES[1:], ids=lambda path: path.name)
def test_every_prompt_set_shares_the_turn_extraction_texts(source: Path) -> None:
    base, other = _task_texts(PROMPT_SOURCES[0]), _task_texts(source)

    assert {key: other[key] for key in EXTRACTION_TASKS} == {
        key: base[key] for key in EXTRACTION_TASKS
    }


ENTITY_TASKS = ("worldstate_extraction", "worldstate_extraction_entities")


@pytest.mark.parametrize("task_id", ENTITY_TASKS)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_turn_extraction_prompts_explain_same_as(source: Path, task_id: str) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert "fülle same_as aus" in text
    assert "auch unter anderem Namen" in text
    assert "Ist etwas wirklich neu, ist same_as null." in text


def _lifetime_values(node: object, owner: str) -> set[str]:
    """The ``lifetime`` values of every schema object that has the property ``owner``."""
    values: set[str] = set()
    if isinstance(node, dict):
        properties = node.get("properties", {})
        if owner in properties:
            values.update(properties.get("lifetime", {}).get("enum", ()))
        for value in node.values():
            values |= _lifetime_values(value, owner)
    elif isinstance(node, list):
        for value in node:
            values |= _lifetime_values(value, owner)
    return values


@pytest.mark.parametrize(
    "source",
    [PROMPT_ROOT / "story.base" / "1.toml", *sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml"))],
    ids=lambda path: path.name,
)
@pytest.mark.parametrize("task_id", ["worldstate_extraction", "worldstate_extraction_facts"])
def test_turn_extraction_prompts_name_the_lifetimes_of_the_response_schema(
    source: Path, task_id: str, tmp_path: Path
) -> None:
    (tmp_path / "story.base").mkdir()
    (tmp_path / "story.base" / "1.toml").write_text(
        source.read_text(encoding="utf-8"), encoding="utf-8"
    )

    text = " ".join(
        FilePromptPackageCatalog(tmp_path).load("story.base", "1").task(task_id).text.split()
    )

    scale = re.search(r"Ordne jeden Fakt in lifetime ein:(.*?)Im Zweifel die kürzere Stufe\.", text)
    assert scale is not None
    assert set(re.findall(r"„(\w+)“", scale.group(1))) == _lifetime_values(
        _turn_extraction_schema(), "statement"
    )


WORLD_TASKS = ("worldstate_initialization", *ENTITY_TASKS)

DESCRIPTION_SENTENCE = (
    "Die Beschreibung sagt, wer oder was etwas ist, nicht, was es gerade tut."
)
CONDITION_SENTENCE = (
    "Ordne jeden Zustand in lifetime ein: „momentan“ für Gesten, Mimik, "
    "Körperhaltungen und flüchtige Gefühle; „anhaltend“ für das, was über den "
    "Moment hinaus bleibt, etwa eine Verletzung, eine Fähigkeit oder ein "
    "zerstörter Ort. Im Zweifel „momentan“."
)
DELTA_SENTENCE = (
    "entity_updates ändert nur Zustände und Aliase; Art, Bezeichnung und "
    "Beschreibung bleiben. added_conditions nennt nur neue oder veränderte "
    "Zustände. ended_conditions nennt Zustände, die nach dem Zug nicht mehr "
    "gelten, mit genau dem Namen aus dem Weltausschnitt. Was du nicht nennst, "
    "bleibt bestehen."
)


@pytest.mark.parametrize("task_id", WORLD_TASKS)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_extraction_prompts_explain_descriptions_and_conditions(
    source: Path, task_id: str
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert DESCRIPTION_SENTENCE in text
    assert CONDITION_SENTENCE in text
    assert "Nur anhaltende, keine Körperhaltungen" not in text
    assert (DELTA_SENTENCE in text) is (task_id in ENTITY_TASKS)
    assert "ändert nur Beschreibung" not in text
    if task_id in ENTITY_TASKS:
        assert "in die Beschreibung oder die Zustände" not in text


def _condition_values(schema: object) -> set[str]:
    return _lifetime_values(schema, "name")


@pytest.mark.parametrize(
    ("schema_of", "task_id"),
    [
        (_initial_extraction_schema, "worldstate_initialization"),
        (_turn_extraction_schema, "worldstate_extraction"),
        (_turn_extraction_schema, "worldstate_extraction_entities"),
    ],
)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_extraction_prompts_name_the_condition_lifetimes_of_the_schema(
    source: Path, task_id: str, schema_of: Callable[[], object]
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    scale = re.search(r"Ordne jeden Zustand in lifetime ein:(.*?)Im Zweifel", text)
    assert scale is not None
    assert set(re.findall(r"„(\w+)“", scale.group(1))) == _condition_values(schema_of())


@pytest.mark.parametrize("source", PROMPT_SOURCES[1:], ids=lambda path: path.name)
def test_every_prompt_set_shares_the_initial_extraction_text(source: Path) -> None:
    key = "worldstate_initialization"

    assert _task_texts(source)[key] == _task_texts(PROMPT_SOURCES[0])[key]
