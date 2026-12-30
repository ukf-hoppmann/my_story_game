from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from story_game.application import Failure, Success
from story_game.application.initialization_errors import StoryInitializationErrorKind
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
    ProposedMainQuest,
)
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationOptions,
    InitialStoryText,
    LLMError,
    LLMErrorKind,
    ModelSelection,
    StoryInitializationPromptResolver,
)
from story_game.application.story_initialization import (
    GenerateInitialStoryState,
    GenerateInitialStoryStateRequest,
)
from story_game.domain import GameConfiguration, PromptProfile
from story_game.infrastructure.llm import FilePromptPackageCatalog


PROMPT_ROOT = Path(__file__).parents[2] / "prompts"


class FixedConfigurationResolver:
    def resolve(self, task):
        assert task.value == "story"
        return Success(
            GenerationConfiguration(
                ModelSelection("lmstudio", "local"),
                GenerationOptions(temperature=0.5),
            )
        )


class RecordingGenerator:
    def __init__(self, result):
        self.result = result
        self.call = None

    def generate(self, call):
        self.call = call
        return self.result


def configuration(
    perspective: str = "third_person_limited",
    control_mode: str = "player",
    quests_enabled: bool = True,
) -> GameConfiguration:
    return GameConfiguration(
        language="de",
        prompt_profile=PromptProfile(
            genre="dark_fantasy",
            tone="balanced",
            prose_style="balanced",
            perspective=perspective,
            pacing="balanced",
            control_mode=control_mode,
            player_agency="strict",
            consequence="balanced",
            challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=("Keine sexualisierte Gewalt",),
        prompt_package_id="story.base",
        prompt_package_version="1",
        quests_enabled=quests_enabled,
    )


def player_character() -> ControllableCharacterSeed:
    return ControllableCharacterSeed("Maren", "Eine vorsichtige Kartografin.")


def operation(generator: RecordingGenerator) -> GenerateInitialStoryState:
    return GenerateInitialStoryState(
        StoryInitializationPromptResolver(FilePromptPackageCatalog(PROMPT_ROOT)),
        FixedConfigurationResolver(),
        generator,
        lambda: datetime(2026, 8, 10, tzinfo=UTC),
    )


def test_generates_an_initialized_story_state_with_the_caller_character() -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Maren hebt die Fackel.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(),
            "Maren und Alma gehen in den Dungeon.",
            (player_character(),),
        )
    )

    assert isinstance(result, Success)
    assert result.data.story_state.initialization is not None
    assert (
        result.data.story_state.initialization.prompt
        == "Maren und Alma gehen in den Dungeon."
    )
    assert result.data.story_state.turns == ()
    assert generator.call.request.initial_prompt == "Maren und Alma gehen in den Dungeon."
    assert generator.call.request.controllable_characters == (player_character(),)
    assert not hasattr(generator.call.request, "world_state")
    assert not hasattr(generator.call.request, "story_state")


def test_generates_continuation_options_alongside_the_opening() -> None:
    generator = RecordingGenerator(
        Success(InitialStoryText("Maren hebt die Fackel.", ("Weitergehen", "Lauschen")))
    )

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(),
            "Maren und Alma gehen in den Dungeon.",
            (player_character(),),
        )
    )

    assert isinstance(result, Success)
    assert result.data.continuation_options == ("Weitergehen", "Lauschen")


@pytest.mark.parametrize(
    "perspective",
    [
        "first_person",
        "second_person",
        "third_person_limited",
        "third_person_omniscient",
    ],
)
def test_player_mode_supports_every_character_bound_perspective(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Maren wartet.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "player"),
            "Maren wartet am Tor.",
            (player_character(),),
        )
    )

    assert isinstance(result, Success)
    assert generator.call.request.controllable_characters == (player_character(),)


@pytest.mark.parametrize(
    "perspective",
    [
        "first_person",
        "second_person",
        "third_person_limited",
        "third_person_omniscient",
    ],
)
def test_player_mode_without_a_character_takes_the_player_from_the_premise(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Leon blättert.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "player"),
            "Leon lernt mit Lea für Kräuterkunde.",
        )
    )

    assert isinstance(result, Success)
    assert generator.call.request.controllable_characters == ()
    assert "keine eigene Figur angelegt" in generator.call.request.system_prompts[-1]


@pytest.mark.parametrize(
    ("control_mode", "seeds"),
    [("player", (ControllableCharacterSeed("Maren"),)), ("director", ())],
)
def test_the_premise_hint_is_absent_with_a_character_or_in_director_mode(
    control_mode: str, seeds: tuple[ControllableCharacterSeed, ...]
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Maren wartet.", ("Weiter",))))

    operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(control_mode=control_mode), "Maren wartet.", seeds
        )
    )

    assert not any(
        "keine eigene Figur angelegt" in prompt
        for prompt in generator.call.request.system_prompts
    )


def test_player_mode_rejects_more_than_one_character_before_calling_the_model() -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Nicht erreichbar.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(),
            "Eine Geschichte beginnt.",
            (player_character(), ControllableCharacterSeed("Alma")),
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.MISSING_PLAYER_CHARACTER
    assert generator.call is None


@pytest.mark.parametrize("perspective", ["first_person", "second_person"])
def test_director_mode_rejects_character_bound_perspectives(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Nicht erreichbar.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "director"),
            "Eine Geschichte beginnt.",
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.INVALID_CONFIGURATION
    assert generator.call is None


@pytest.mark.parametrize(
    "perspective", ["third_person_limited", "third_person_omniscient"]
)
def test_director_mode_accepts_one_or_more_controllable_characters(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Die Szene beginnt.", ("Weiter",))))
    maren = ControllableCharacterSeed("Maren")
    jonas = ControllableCharacterSeed("Jonas")

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "director"),
            "Eine Geschichte beginnt.",
            (maren, jonas),
        )
    )

    assert isinstance(result, Success)
    assert generator.call.request.controllable_characters == (maren, jonas)


@pytest.mark.parametrize(
    "perspective", ["third_person_limited", "third_person_omniscient"]
)
def test_director_mode_rejects_duplicate_controllable_character_names(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Nicht erreichbar.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "director"),
            "Eine Geschichte beginnt.",
            (ControllableCharacterSeed("Maren"), ControllableCharacterSeed("maren")),
        )
    )

    assert isinstance(result, Failure)
    assert (
        result.error.kind
        is StoryInitializationErrorKind.DUPLICATE_CONTROLLABLE_CHARACTER
    )
    assert generator.call is None


@pytest.mark.parametrize(
    "perspective", ["third_person_limited", "third_person_omniscient"]
)
def test_director_mode_omits_player_agency_and_allows_no_character(
    perspective: str,
) -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Die Szene beginnt.", ("Weiter",))))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(perspective, "director"),
            "Eine Geschichte beginnt.",
        )
    )

    assert isinstance(result, Success)
    assert generator.call.request.controllable_characters == ()
    assert "player_agency:" not in generator.call.request.configuration


def test_keeps_a_model_failure_as_the_visible_cause() -> None:
    generator = RecordingGenerator(
        Failure(LLMError(LLMErrorKind.TIMEOUT, "Zeitüberschreitung", retryable=True))
    )

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(),
            "Maren geht los.",
            (player_character(),),
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryInitializationErrorKind.MODEL_FAILURE
    assert result.error.cause is not None
    assert result.error.cause.kind is LLMErrorKind.TIMEOUT


QUEST_TEXT = (
    FilePromptPackageCatalog(PROMPT_ROOT)
    .load("story.base", "1")
    .task("main_quest_opening")
    .text
)


def test_an_opening_with_quests_asks_for_the_main_quest_and_passes_it_on() -> None:
    quest = ProposedMainQuest("Den Bruder finden", "Maren findet ihren Bruder.")
    generator = RecordingGenerator(Success(InitialStoryText("Prosa.", (), quest)))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(), "Maren sucht ihren Bruder.", (player_character(),)
        )
    )

    assert generator.call.request.main_quest_wanted is True
    assert QUEST_TEXT.strip() in generator.call.request.system_prompts
    assert isinstance(result, Success)
    assert result.data.main_quest == quest


def test_an_opening_without_quests_asks_for_none() -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Prosa.", ())))

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(
            configuration(quests_enabled=False),
            "Maren sucht ihren Bruder.",
            (player_character(),),
        )
    )

    assert generator.call.request.main_quest_wanted is False
    assert not any("main_quest" in text for text in generator.call.request.system_prompts)
    assert isinstance(result, Success)
    assert result.data.main_quest is None


@pytest.mark.parametrize(("title", "description"), [(" ", "Text"), ("Text", "")])
def test_a_proposed_main_quest_needs_both_texts(title: str, description: str) -> None:
    with pytest.raises(ValueError):
        ProposedMainQuest(title, description)


def test_the_main_quest_task_has_the_approved_wording() -> None:
    assert " ".join(QUEST_TEXT.split()) == (
        "Diese Geschichte hat eine Hauptquest: das große Vorhaben der Spielerfigur "
        "oder, wenn mehrere Figuren gespielt werden, ihr gemeinsames. Leite sie aus "
        "dem Initialprompt, den erzählerischen Vorgaben und deiner Eröffnung ab und "
        "gib sie in main_quest zurück. title nennt das Vorhaben in höchstens acht "
        "Wörtern, etwa „Den verschwundenen Bruder finden“. description sagt in ein "
        "bis zwei Sätzen, was erreicht werden soll und woran man erkennt, dass es "
        "geschafft ist. stages sagt, was erreicht sein muss, damit die Quest "
        "erledigt ist: ein bis drei Etappen mit text und target. Meistens ist es "
        "genau eine mit target 1, etwa „Den Schatz finden“. target ist nur größer "
        "als 1, wenn die Quest selbst mehrere gleichartige Dinge verlangt, etwa "
        "„Ein Siegel finden“ mit target 3. Lege dann eine Zahl von 2 bis 5 fest "
        "und schreibe nie „mehrere“ oder „einige“. Eine weitere Etappe gibt es "
        "nur, wenn die Quest selbst noch etwas anderes verlangt, etwa erst drei "
        "kleine Aufträge, dann einen großen. Schritte auf dem Weg sind keine "
        "Etappen, etwa „Die Karte finden“ bei einer Schatzsuche. text nennt ein "
        "Ergebnis, das erkennbar abgeschlossen ist: „Einen kleinen Auftrag "
        "erledigen“, nicht „annehmen“. title, description und stages "
        "widersprechen sich nicht. Die Quest trägt über viele Abschnitte. Sie ist nicht der "
        "nächste Schritt und schreibt keinen Weg vor. Auch eine ruhige Geschichte "
        "hat eine; formuliere sie dann offen, etwa „Ihr Vertrauen gewinnen“. Verrate "
        "darin nichts, was die Spielerfigur noch nicht wissen kann. Erwähne die "
        "Quest in der Erzählung nicht als Aufgabe."
    )


def test_the_suggested_title_of_the_opening_is_passed_on() -> None:
    generator = RecordingGenerator(
        Success(InitialStoryText("Prosa.", (), suggested_title="Der alte Dungeon"))
    )

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(configuration(), "Maren wartet.")
    )

    assert isinstance(result, Success)
    assert result.data.suggested_title == "Der alte Dungeon"


@pytest.mark.parametrize("blank_title", ["", "   "], ids=["empty", "whitespace"])
def test_a_blank_title_falls_back_to_a_timestamped_default(blank_title: str) -> None:
    generator = RecordingGenerator(
        Success(InitialStoryText("Prosa.", (), suggested_title=blank_title))
    )

    result = operation(generator).apply(
        GenerateInitialStoryStateRequest(configuration(), "Maren wartet.")
    )

    assert isinstance(result, Success)
    assert result.data.suggested_title == "Neue Geschichte – 10.08.2026 00:00"


def test_the_opening_prompt_asks_for_a_title() -> None:
    generator = RecordingGenerator(Success(InitialStoryText("Prosa.", ())))

    operation(generator).apply(
        GenerateInitialStoryStateRequest(configuration(), "Maren wartet.")
    )

    assert "suggested_title" in generator.call.request.system_prompts[0]
