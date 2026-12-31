from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from story_game.application import Success
from story_game.application.llm import StoryPromptSelectionResolver
from story_game.application.select_extraction_excerpt import (
    ExtractionExcerptLimits,
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.profile_text import profile_text
from story_game.application.story_prompt_sections import (
    configuration_text,
    extraction_projection,
    story_state_text,
    world_state_text,
)
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.domain import (
    CharacterProfile,
    Gender,
    KnowledgeEntry,
    StorySequence,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application import turn_context_world as w


PROMPT_ROOT = Path(__file__).parents[2] / "prompts"


def selection():
    return StoryPromptSelectionResolver(FilePromptPackageCatalog(PROMPT_ROOT)).resolve(
        w.configuration()
    )


def context(player_input: str = "Ich frage den Wirt.", *narrations: str):
    state = w.game_state((w.TAVERN,), *narrations)
    result = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), player_input)
    )
    assert isinstance(result, Success), result
    return result.data


def test_configuration_text_resolves_option_ids_into_readable_instructions() -> None:
    text = configuration_text(selection())

    assert "Sprache: de" in text
    assert "Erzählerische Grenzen: Keine sexualisierte Gewalt" in text
    # The stored profile holds option IDs; only their descriptions may reach the
    # model, because the adapter must not interpret IDs itself.
    assert "dark_fantasy" not in text
    assert "second_person" not in text
    assert "Eine raue, ressourcenarme" in text


def test_configuration_text_covers_every_resolved_category() -> None:
    resolved = selection()

    text = configuration_text(resolved)

    for option in resolved.options:
        assert option.description in text


def test_world_state_text_carries_the_selected_world() -> None:
    text = world_state_text(context())

    assert "Wirtshaus" in text
    assert "Bertram" in text
    assert "Silber verletzt Geister." in text
    assert "Finde den Geheimgang" in text


def test_world_state_text_names_only_the_filled_fields_of_a_profile() -> None:
    selected = context()
    bertram = next(item for item in selected.entities if item.label == "Bertram")
    profile = CharacterProfile(age="um die 60", abilities="kennt jeden im Ort")
    with_profile = replace(
        selected,
        entities=tuple(
            replace(item, profile=profile) if item is bertram else item
            for item in selected.entities
        ),
    )

    text = world_state_text(with_profile)

    assert "Steckbrief: Alter: um die 60; Fähigkeiten: kennt jeden im Ort" in text
    assert text.count("Steckbrief:") == 1
    assert "Geschlecht" not in text


def test_a_profile_is_named_in_the_words_of_the_prompt() -> None:
    profile = CharacterProfile(gender=Gender.DIVERSE, background="Botin", traits="stur")

    assert profile_text(profile) == (
        "Steckbrief: Geschlecht: divers; Hintergrund: Botin; Charakterzüge: stur"
    )


def test_only_the_player_character_is_marked_and_no_technical_role_is_shown() -> None:
    # Without goals: their owners are players too and would be listed.
    state = w.game_state((w.TAVERN,))
    state = replace(state, world=replace(state.world, goals=()))
    result = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), "Ich frage den Wirt.")
    )
    assert isinstance(result, Success), result
    selected = result.data

    text = world_state_text(selected)

    # A model copied "Rolle: player" into the background of the character.
    assert "Maren (character) — Spielerfigur" in text
    assert text.count("Spielerfigur") == 1
    assert not [word for word in ("Rolle:", "player", "neutral", "npc") if word in text]


def test_world_state_text_names_the_scene() -> None:
    text = world_state_text(context())

    assert "Wirtshaus" in text.split("[entities]")[0]


def test_hidden_facts_appear_without_any_special_marking() -> None:
    """First cut deliberately does not mark visibility; see TASK-018."""
    text = world_state_text(context())

    assert "Bertram wird die Gruppe verraten." in text
    assert "director_only" not in text


def test_an_empty_selection_yields_a_readable_placeholder() -> None:
    empty = replace(
        context(),
        scene_locations=(),
        entities=(),
        links=(),
        facts=(),
        knowledge=(),
        rules=(),
        goals=(),
        controlled_entities=(),
    )

    text = world_state_text(empty)

    assert text.strip() != ""
    assert "keine" in text.casefold()


def test_story_state_text_carries_summary_and_recent_turns_in_order() -> None:
    text = story_state_text(context("Ich warte.", "Erster Zug.", "Zweiter Zug."))

    assert "Maren hat das Wirtshaus erreicht." in text
    assert text.index("Erster Zug.") < text.index("Zweiter Zug.")


def test_story_state_text_stays_readable_before_the_first_turn() -> None:
    text = story_state_text(context("Ich sehe mich um."))

    assert text.strip() != ""


def excerpt(narration: str = "Bertram nickt.", world=None, **limits):
    result = build_extraction_excerpt_selection(
        ExtractionExcerptLimits(**limits)
    ).apply(
        SelectExtractionExcerptRequest(world or w.world(), (w.MAREN,), narration)
    )
    assert isinstance(result, Success), result
    return result.data


def section(text: str, name: str) -> list[str]:
    block = next(b for b in text.split("\n\n") if b.startswith(f"[{name}]\n"))
    return block.split("\n")[1:]


def test_the_extraction_projection_hands_out_a_handle_per_object() -> None:
    selected = excerpt()

    projection = extraction_projection(selected)

    assert tuple(projection.entity_handles.values()) == tuple(
        entity.id for entity in selected.register
    )
    assert set(projection.link_handles.values()) == {
        link.id for link in selected.links
    }
    assert set(projection.fact_handles.values()) == {
        fact.id for fact in selected.facts
    }


def test_the_register_shows_one_line_per_entry_with_kind_and_aliases() -> None:
    projection = extraction_projection(excerpt())

    lines = section(projection.text, "register")

    assert len(lines) == len(w.entities())
    assert lines[0] == "e1 character Maren"
    assert "e3 character Bertram | der Wirt" in lines


def test_entities_are_listed_in_full_only_when_detailed_and_keep_their_handle() -> None:
    selected = excerpt()

    projection = extraction_projection(selected)

    detailed = {line.split()[0] for line in section(projection.text, "entities")}
    assert detailed == projection.detailed_handles
    assert {projection.entity_handles[h] for h in detailed} == {
        item.id for item in selected.detailed
    }
    assert len(detailed) < len(projection.entity_handles)


def test_the_sections_come_in_a_fixed_order() -> None:
    text = extraction_projection(excerpt()).text

    assert [b.split("\n")[0] for b in text.split("\n\n")] == [
        "[scene]", "[register]", "[entities]", "[relations]", "[facts]"
    ]


def test_a_cut_register_says_that_entries_are_missing() -> None:
    full = extraction_projection(excerpt())
    cut = extraction_projection(excerpt(max_detailed=3, max_register=4))

    note = "(weitere Einträge fehlen)"
    assert note not in full.text
    assert section(cut.text, "register")[-1] == note
    assert len(section(cut.text, "register")) == 5
    assert cut.truncated


def test_handles_are_short_and_never_a_stable_id() -> None:
    """Long identifiers cost tokens and local models mistype them."""
    selected = excerpt()

    projection = extraction_projection(selected)

    assert all(len(handle) <= 6 for handle in projection.entity_handles)
    for entity in selected.register:
        assert str(entity.id) not in projection.text


def test_the_projection_is_deterministic() -> None:
    selected = excerpt()

    assert extraction_projection(selected) == extraction_projection(selected)


def test_handles_of_different_object_kinds_do_not_collide() -> None:
    projection = extraction_projection(excerpt())

    handles = (
        set(projection.entity_handles)
        | set(projection.link_handles)
        | set(projection.fact_handles)
    )
    assert len(handles) == (
        len(projection.entity_handles)
        + len(projection.link_handles)
        + len(projection.fact_handles)
    )


def test_the_projection_survives_an_empty_selection() -> None:
    empty = replace(
        excerpt(), register=(), detailed=(), scene_locations=(), links=(), facts=()
    )

    projection = extraction_projection(empty)

    assert projection.entity_handles == {}
    assert projection.text.strip() != ""


def test_the_fact_line_names_who_knows_it_and_there_is_no_knowledge_section() -> None:
    selected = context()
    (entry,) = selected.knowledge
    labels = {entity.id: entity.label for entity in selected.entities}
    knower = labels[entry.actor_id]
    statement = next(f.statement for f in selected.facts if f.id == entry.fact_id)

    text = world_state_text(selected)

    assert "[knowledge]" not in text
    (line,) = [line for line in section(text, "facts") if statement in line]
    assert line.endswith(f"{statement} (wissen: {knower})")
    assert text.count("(wissen:") == 1


def test_the_extraction_names_who_knows_a_fact_but_not_who_forgot_it() -> None:
    world = w.world()
    (entry,) = world.knowledge
    world = replace(
        world,
        knowledge=(
            entry,
            KnowledgeEntry(w.MAREN, entry.fact_id, StorySequence(1), StorySequence(2)),
            KnowledgeEntry(w.BRUDER, entry.fact_id, StorySequence(2)),
        ),
    )

    text = extraction_projection(excerpt(world=world)).text

    (line,) = [x for x in section(text, "facts") if "Geheimgang" in x]
    assert line.endswith("Bertram kennt den Geheimgang. (wissen: Bertram, Jonas)")
    assert text.count("(wissen:") == 1


def test_a_knower_outside_the_register_is_not_named_by_its_id() -> None:
    world = w.world()
    (entry,) = world.knowledge
    world = replace(
        world,
        knowledge=(entry, KnowledgeEntry(w.ALMA, entry.fact_id, StorySequence(2))),
    )

    selected = excerpt(world=world, max_detailed=3, max_register=3)

    assert w.ALMA not in {item.id for item in selected.register}
    assert str(w.ALMA) not in extraction_projection(selected).text
