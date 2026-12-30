from __future__ import annotations

import re
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import (
    PART_AREAS,
    ExtractionPart,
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
        "story_continuation",
        "main_quest_opening",
        "main_quest_narration",
        "main_quest_check",
        "main_quest_next",
        "story_summary",
        "scene_image_prompt",
        "scene_image_prompt_tags",
        "scene_image_prompt_compact",
        "worldstate_initialization",
        "worldstate_extraction",
        "worldstate_extraction_entities",
        "worldstate_extraction_relations",
        "worldstate_extraction_facts",
        "worldstate_extraction_opening",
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
        "prose_and_dialogue_style",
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


def _quest_task(task_id: str) -> str:
    text = FilePromptPackageCatalog(PROMPT_ROOT).load("story.base", "1").task(task_id).text
    return " ".join(text.split())


def test_opening_and_next_quest_ask_for_stages_in_the_same_words() -> None:
    def paragraph(task_id: str) -> str:
        text = _quest_task(task_id)
        start = text.index("stages sagt")
        return text[start : text.index("widersprechen sich nicht.", start)]

    assert paragraph("main_quest_opening") == paragraph("main_quest_next")
    assert "Meistens ist es genau eine mit target 1" in paragraph("main_quest_next")


def test_the_check_prompt_leaves_the_counting_to_the_game() -> None:
    text = _quest_task("main_quest_check")

    assert "das Spiel zählt" in text
    assert "completed" not in text


def test_the_narration_prompt_reads_the_stages() -> None:
    assert "Stehen Etappen dabei" in _quest_task("main_quest_narration")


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
            'id = "story_continuation"',
            'text = "continue"',
            "",
            "[[tasks]]",
            'id = "main_quest_opening"',
            'text = "main quest"',
            "",
            "[[tasks]]",
            'id = "main_quest_narration"',
            'text = "quest direction"',
            "",
            "[[tasks]]",
            'id = "main_quest_check"',
            'text = "quest check"',
            "",
            "[[tasks]]",
            'id = "main_quest_next"',
            'text = "next quest"',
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
            'id = "worldstate_extraction_opening"',
            'text = "opening extract"',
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


def test_every_prompt_set_shares_the_turn_extraction_texts() -> None:
    """Holds without a shipped set, too: then there is nothing to compare."""
    base = _task_texts(PROMPT_SOURCES[0])

    for source in PROMPT_SOURCES[1:]:
        other = _task_texts(source)
        assert {key: other[key] for key in EXTRACTION_TASKS} == {
            key: base[key] for key in EXTRACTION_TASKS
        }, source.name


ENTITY_TASKS = ("worldstate_extraction", "worldstate_extraction_entities")


@pytest.mark.parametrize("task_id", ENTITY_TASKS)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_turn_extraction_prompts_explain_same_as(source: Path, task_id: str) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert "fülle same_as aus" in text
    assert "auch unter anderem Namen" in text
    assert "Ist etwas wirklich neu, ist same_as null." in text


@pytest.mark.parametrize("task_id", ENTITY_TASKS)
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_turn_extraction_prompts_explain_the_new_name(source: Path, task_id: str) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert "Eigenname (new_name in entity_updates), nur für Figuren" in text
    assert "ist das keine neue Figur" in text
    assert "Steht der Name schon im [register] oder fällt keiner, ist new_name null." in text
    assert "Art, Bezeichnung und Beschreibung" not in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_only_the_calls_for_entities_ask_for_a_new_name(source: Path) -> None:
    asking = {key for key, text in _task_texts(source).items() if "new_name" in text}

    assert asking == set(ENTITY_TASKS)


def _lifetime_values(schema: object, definition: str) -> set[str]:
    """The values the response schema allows for one ``lifetime`` field."""
    return set(schema["$defs"][definition]["properties"]["lifetime"]["enum"])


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

    scale = re.search(r"in lifetime ein:(.*?)Im Zweifel die kürzere Stufe\.", text)
    assert scale is not None
    assert set(re.findall(r"„(\w+)“", scale.group(1))) == _lifetime_values(
        _turn_extraction_schema(), "_WireFactWithEvidence"
    )


CONDITION_TASKS = (
    "worldstate_initialization",
    "worldstate_extraction",
    "worldstate_extraction_entities",
)


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", CONDITION_TASKS)
def test_extraction_prompts_name_the_condition_lifetimes_of_the_schema(
    source: Path, task_id: str
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())
    schema = (
        _initial_extraction_schema()
        if task_id == "worldstate_initialization"
        else _turn_extraction_schema()
    )

    sentence = re.search(r"Die lifetime eines Zustands ist ([^.]*)\.", text)
    assert sentence is not None
    assert set(re.findall(r"„(\w+)“", sentence.group(1))) == _lifetime_values(
        schema, "WireCondition"
    )
    assert "Im Zweifel „momentan“." in text
    assert "nicht was es gerade tut" in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", ENTITY_TASKS)
def test_extraction_prompts_limit_updates_to_lasting_changes(
    source: Path, task_id: str
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert "Nur wenn etwas Anhaltendes neu ist oder endet" in text
    assert "new_conditions" in text and "ended_conditions" in text
    assert "Vorhandenes nicht wiederholen" in text
    assert "Beschreibung, Zustände oder Aliase" not in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_every_prompt_set_shares_the_initial_extraction_text(source: Path) -> None:
    base = _task_texts(PROMPT_ROOT / "story.base" / "1.toml")

    assert _task_texts(source)["worldstate_initialization"] == base["worldstate_initialization"]


PLAYER_ACTION_PARAGRAPH = (
    "Was der Spieler als Handlung nennt, geschieht in diesem Abschnitt, und der "
    "Abschnitt erzählt auch, was darauf folgt. Spricht die Spielerfigur jemanden an "
    "oder fragt sie etwas, antwortet die angesprochene Figur noch im selben Abschnitt "
    "in wörtlicher Rede. Beende den Abschnitt nie mit der Frage der Spielerfigur. "
    "Halte den Weg bis zur Antwort kurz. Nennt der Spieler einen Weg oder ein Ziel, "
    "kommen die Figuren dort an, und der Abschnitt endet am neuen Ort. Hält sie etwas "
    "auf oder weigert sich "
    "eine andere Figur, erzähle, was geschieht. Wiederhole die Eingabe nicht mit "
    "ihren eigenen Worten, sondern erzähle, wie es geschieht und was daraus folgt."
)


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_every_story_prompt_carries_out_what_the_player_names(source: Path) -> None:
    text = _task_texts(source)["story_generation"]

    paragraphs = [" ".join(block.split()) for block in text.split("\n\n")]
    assert paragraphs.count(PLAYER_ACTION_PARAGRAPH) == 1


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_the_scene_is_explained_only_where_it_is_asked(source: Path) -> None:
    texts = {key: " ".join(text.split()) for key, text in _task_texts(source).items()}

    for task_id in ENTITY_TASKS:
        assert "Verlassen die Figuren den Raum, ist es der neue Ort" in texts[task_id]
        assert "nur Orte, niemals Figuren oder Gegenstände" in texts[task_id]
    # The relations call only reads the section [scene].
    relations = texts["worldstate_extraction_relations"]
    assert "scene" not in relations.replace("[scene]", "")
    assert "Entitäten, Schauplatz und Fakten übernimmt ein anderer Aufruf" in relations


@pytest.mark.parametrize(
    ("task_id", "part"),
    [
        ("worldstate_extraction_entities", ExtractionPart.ENTITIES),
        ("worldstate_extraction_relations", ExtractionPart.RELATIONS),
        ("worldstate_extraction_facts", ExtractionPart.FACTS),
    ],
)
def test_a_part_prompt_names_only_areas_of_its_schema(task_id, part) -> None:
    text = _task_texts(PROMPT_SOURCES[0])[task_id]
    others = {
        area for other in ExtractionPart if other is not part for area in PART_AREAS[other]
    }

    assert not [area for area in others - {"scene"} if area in text]


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", ENTITY_TASKS)
def test_turn_extraction_prompts_name_the_item_types_of_the_schema(
    source: Path, task_id: str
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())
    field = _turn_extraction_schema()["$defs"]["_WireNewEntityWithEvidence"]["properties"]["item_type"]

    scale = re.search(r"in item_type ein:(.*?)Eine herausgerissene Seite", text)
    assert scale is not None
    assert re.findall(r"„(\w+)“", scale.group(1)) == field["anyOf"][0]["enum"]
    assert "Für alles, was kein item ist, ist item_type null." in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_the_initial_extraction_names_the_item_types_of_the_schema(
    source: Path,
) -> None:
    text = " ".join(_task_texts(source)["worldstate_initialization"].split())
    field = _initial_extraction_schema()["$defs"]["_WireEntity"]["properties"]["item_type"]

    scale = re.search(r"in item_type ein:(.*?)Eine herausgerissene Seite", text)
    assert scale is not None
    assert re.findall(r"„(\w+)“", scale.group(1)) == field["anyOf"][0]["enum"]
    assert "Für alles, was kein item ist, ist item_type null." in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", CONDITION_TASKS)
def test_extraction_prompts_explain_the_profile_of_the_schema(
    source: Path, task_id: str
) -> None:
    text = " ".join(_task_texts(source)[task_id].split())
    schema = (
        _initial_extraction_schema()
        if task_id == "worldstate_initialization"
        else _turn_extraction_schema()
    )

    line = re.search(r"Steckbrief \(profile\), nur für Figuren:(.*?)\. Trag", text)
    assert line is not None
    assert re.findall(r"\b([a-z]+) \(", line.group(1)) == list(
        schema["$defs"]["WireProfile"]["properties"]
    )
    assert "Bei Figuren immer leer, dafür ist profile da." in text
    gender = schema["$defs"]["WireProfile"]["properties"]["gender"]["anyOf"][0]["enum"]
    named = re.search(r"gender \((.*?)\)", line.group(1))
    assert named is not None
    assert re.findall(r"„(\w+)“", named.group(1)) == gender
    assert "„er“ ist „männlich“, „sie“ ist „weiblich“" in text
    assert "gehören in die Beschreibung oder die Zustände der Figur" not in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_turn_extraction_prompts_fill_only_what_is_missing(source: Path) -> None:
    texts = _task_texts(source)

    for task_id in ENTITY_TASKS:
        assert "das im Steckbrief einer vorhandenen Figur noch fehlt" in texts[task_id]
    # What belongs into the profile is no fact of its own.
    assert "was in den Steckbrief einer Figur gehört" in texts["worldstate_extraction_facts"]
    assert "etwa Alter" not in texts["worldstate_initialization"]


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_opening_and_turn_treat_the_profile_alike(source: Path) -> None:
    texts = _task_texts(source)

    (paragraph,) = [
        block
        for block in texts["story_generation"].split("\n\n")
        if block.startswith("Was der Steckbrief einer Figur sagt, steht fest")
    ]
    assert texts["story_initialization"].count(paragraph.strip()) == 1


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", CONDITION_TASKS)
def test_opening_and_turn_define_places_and_items_alike(source: Path, task_id: str) -> None:
    """A ship the story plays in is a place; built-in things count when they matter."""
    text = " ".join(_task_texts(source)[task_id].split())

    assert (
        "Auch ein Schiff, ein Raumschiff, eine Kutsche oder ein Haus ist eine "
        "location, wenn die Handlung darin spielt, nie ein item." in text
    )
    assert "oder es ist fest eingebaut und für die Handlung wichtig" in text
    assert "Eingebautes ohne eigene Rolle ist Kulisse und kein Eintrag." in text
    assert "Nebel, Wolken, Wetter und Landschaft sind nie ein item." in text
    assert "das jemand besitzen oder weitergeben kann" not in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize("task_id", CONDITION_TASKS)
def test_an_important_built_in_thing_is_a_thing_of_its_own(source: Path, task_id: str) -> None:
    """Otherwise the approval drops as part or scenery what the item rule allows."""
    text = " ".join(_task_texts(source)[task_id].split())

    thing = re.search(r"„ding“ ist (.*?);", text)
    assert thing is not None
    assert "mitnehmen" in thing.group(1)
    assert "fest eingebaut und für die Handlung wichtig" in thing.group(1)


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
@pytest.mark.parametrize(
    "task_id",
    ["worldstate_initialization", "worldstate_extraction", "worldstate_extraction_relations"],
)
def test_the_calls_for_links_place_a_room_in_its_ship(source: Path, task_id: str) -> None:
    text = " ".join(_task_texts(source)[task_id].split())

    assert "bekommt der Raum ein located_in dorthin und die Figur eines zum Raum" in text
    assert "verwende related_to, nicht possesses" in text


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_the_initial_extraction_starts_with_the_places(source: Path) -> None:
    text = " ".join(_task_texts(source)["worldstate_initialization"].split())

    steps = [text.index(step) for step in ("1. Wo spielt", "2. Wer ist dort", "3. Welche Gegenstände")]
    assert steps == sorted(steps)
    assert steps[-1] < text.index("Relevanz-Filter")
    assert "als erste Einträge in entities" in text
    assert "Gib jedem genau eine Zuordnung" in text
    assert "nur Namen, die als local_ref in entities stehen" in text
    # Counting before the answer needs thinking, which this call does without.
    assert "Zähle vor der Antwort" not in text
    assert "je source_ref höchstens einmal" in text


CONTINUATION_INSTRUCTION = (
    "Der Spieler gibt diesmal nichts vor. Erzähle direkt vom letzten Satz aus weiter. "
    "Ist eine Frage offen, wird sie zuerst beantwortet. Die anderen Figuren handeln "
    "und sprechen von sich aus, und die Szene kommt erkennbar voran. Wiederhole nicht, "
    "was schon erzählt ist. Gibt es eine Spielerfigur, darf sie dabei Kleinigkeiten "
    "tun, die sich aus der Szene ergeben, zum Beispiel nicken, zuhören oder mitgehen, "
    "auch wenn der Agency-Modus sonst keine Handlung ohne Eingabe erlaubt. Sie trifft "
    "keine Entscheidung, beginnt nichts Neues und sagt höchstens ein kurzes Wort. "
    "Müsste sie sich entscheiden, endet der Abschnitt davor."
)


def test_every_shipped_package_and_set_carries_the_same_continuation_instruction() -> None:
    files = [PROMPT_ROOT / "story.base" / "1.toml"]
    files += sorted((PROMPT_ROOT / "story.base" / "sets").glob("*.toml"))
    texts = []
    for path in files:
        tasks = tomllib.loads(path.read_text(encoding="utf-8"))["tasks"]
        texts.append(
            next(task["text"] for task in tasks if task["id"] == "story_continuation")
        )

    assert len(set(texts)) == 1
    assert " ".join(texts[0].split()) == CONTINUATION_INSTRUCTION


def test_the_profile_is_explained_with_the_same_words_everywhere() -> None:
    lines = set()
    for source in PROMPT_SOURCES:
        texts = _task_texts(source)
        for task_id in CONDITION_TASKS:
            (line,) = [
                line
                for line in texts[task_id].splitlines()
                if line.startswith("- Steckbrief (profile), nur für Figuren:")
            ]
            lines.add(line)
        for text in texts.values():
            assert "Rolle und Herkunft" not in text
            assert "Hintergrund, Eigenschaften" not in text
    assert len(lines) == 1
    # A lasting trait is told apart from a mood by examples of both.
    assert re.search(r"traits \(bleibende Charakterzüge.*keine Stimmung", lines.pop())


STYLE_PRIORITY_PARAGRAPH = (
    "Der Prosa-Stil (prose_style) in [configuration] entscheidet, wie viel Raum "
    "wörtliche Rede, Handlung und Beschreibung bekommen. Er geht den allgemeinen "
    "Stilregeln vor."
)

DIALOGUE_STYLE = (
    "Gespräche stehen im Mittelpunkt. Ist jemand da und gibt es etwas zu besprechen, "
    "etwa eine Frage, ein Anliegen, einen Streit oder etwas Persönliches, dann führen "
    "die Figuren das Gespräch wirklich: Je nach Szene besteht etwa ein Viertel bis drei "
    "Viertel des Abschnitts aus wörtlicher Rede, mit mehreren Redebeiträgen statt einer "
    "einzelnen Antwort. Die anderen Figuren sprechen von sich aus, fragen nach, "
    "widersprechen, erzählen von sich und reden auch miteinander. Gestik und Umgebung "
    "stützen die Rede dabei in kurzen Sätzen. Wörtliche Rede zählt nicht zu den Absätzen "
    "der gewählten Länge. Gibt es gerade nichts Sinnvolles zu besprechen, beschreibe "
    "einfach die Szene; erfinde dafür weder eine Figur noch belangloses Gerede. Gibt es "
    "eine Spielerfigur, sagt sie weiter nur, was der Spieler vorgibt."
)


def _option_text(source: Path, category_id: str, option_id: str) -> str:
    categories = tomllib.loads(source.read_text(encoding="utf-8"))["categories"]
    (text,) = [
        option["description"]
        for category in categories
        if category["id"] == category_id
        for option in category["options"]
        if option["id"] == option_id
    ]
    return " ".join(text.split())


@pytest.mark.parametrize("task_id", ["story_initialization", "story_generation"])
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_opening_and_turn_let_the_prose_style_win(source: Path, task_id: str) -> None:
    text = _task_texts(source)[task_id]

    paragraphs = [" ".join(block.split()) for block in text.split("\n\n")]
    assert paragraphs.count(STYLE_PRIORITY_PARAGRAPH) == 1


@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_the_dialogue_style_asks_for_talk_only_where_there_is_something_to_say(
    source: Path,
) -> None:
    assert _option_text(source, "prose_style", "dialogue_driven") == DIALOGUE_STYLE


@pytest.mark.parametrize("option_id", ["short", "standard", "long"])
@pytest.mark.parametrize("source", PROMPT_SOURCES, ids=lambda path: path.name)
def test_the_length_leaves_the_amount_of_dialogue_to_the_prose_style(
    source: Path, option_id: str
) -> None:
    assert "Dialog" not in _option_text(source, "length", option_id)
