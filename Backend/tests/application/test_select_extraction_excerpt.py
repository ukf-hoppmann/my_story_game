"""The excerpt the turn extraction sees, chosen from the new narration (TASK-099)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.select_extraction_excerpt import (
    ExtractionExcerptLimits,
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
    shares_head_noun,
)
from story_game.domain import (
    EntityKind,
    EntityLink,
    Fact,
    RelationKind,
    StorySequence,
    WorldEntity,
)
from tests.application import turn_context_world as w
from tests.ids import sid

LAMP = "schwere, bronzefarbene Wandlampe"


@pytest.mark.parametrize(
    ("name", "narration"),
    [
        (LAMP, "Du greifst nach der Lampe."),
        ("alte Lampe", "Die Wandlampe flackert."),
        ("Kerzen", "Eine Kerze erlischt."),
        ("Die Hütte", "Vor den Hütten liegt Schnee."),
        ("Bote", "Der Botes Mantel ist nass."),
    ],
)
def test_a_head_noun_is_found_despite_endings_and_compounds(name, narration) -> None:
    assert shares_head_noun((name,), narration)


@pytest.mark.parametrize(
    ("name", "narration"),
    [
        (LAMP, "Die schwere Tür ist bronzefarbene Zierde."),
        ("Lampe", "lampen ohne großen Anfangsbuchstaben zählen nicht."),
        ("Ada", "Ada ruft."),
        ("grauer Turm", "Der Sturz war tief."),
    ],
)
def test_other_words_are_no_head_noun_hit(name, narration) -> None:
    assert not shares_head_noun((name,), narration)


def test_an_alias_counts_as_well() -> None:
    assert shares_head_noun(("Bertram", "der Gastwirt"), "Der Wirt nickt.")


JUG = sid("jug")


def extended_world():
    """The shared world plus an item without any relation."""
    base = w.world()
    return replace(
        base, entities=(*base.entities, WorldEntity(JUG, EntityKind.ITEM, "Messingkrug"))
    )


def select(narration="Es wird still.", world=None, controlled=(w.MAREN,), **limits):
    result = build_extraction_excerpt_selection(
        ExtractionExcerptLimits(**limits)
    ).apply(
        SelectExtractionExcerptRequest(world or extended_world(), controlled, narration)
    )
    assert isinstance(result, Success), result
    return result.data


def ids(items):
    return tuple(item.id for item in items)


def test_every_active_entity_is_in_the_register_in_world_order() -> None:
    world = extended_world()

    excerpt = select(world=world)

    assert ids(excerpt.register) == ids(world.active_entities)
    assert JUG not in ids(excerpt.detailed)
    assert not excerpt.truncated and not excerpt.register_truncated


def test_inactive_entities_are_neither_listed_nor_detailed() -> None:
    world = extended_world()
    at = StorySequence(1)
    entities = tuple(
        replace(item, inactive_at=at) if item.id == w.SWORD else item
        for item in world.entities
    )

    excerpt = select("Das Silberschwert glänzt.", replace(world, entities=entities))

    assert w.SWORD not in ids(excerpt.register)
    assert w.SWORD not in ids(excerpt.detailed)
    assert all(w.SWORD not in (x.source_id, x.target_id) for x in excerpt.links)


def test_details_cover_player_scene_and_their_direct_neighbours() -> None:
    excerpt = select()

    assert set(ids(excerpt.detailed)) == {
        w.MAREN, w.TAVERN, w.WIRT, w.SWORD, w.LAMP
    }
    assert ids(excerpt.scene_locations) == (w.TAVERN,)


def test_a_named_entry_and_its_neighbours_get_details() -> None:
    excerpt = select("Alma winkt.")

    assert {w.ALMA, w.FOREST, w.GUILD} <= set(ids(excerpt.detailed))
    assert w.BRUDER not in ids(excerpt.detailed)


def test_a_descriptive_name_is_found_by_its_head_noun() -> None:
    world = extended_world()
    lamp = WorldEntity(sid("wall-lamp"), EntityKind.ITEM, LAMP)
    world = replace(world, entities=(*world.entities, lamp))

    excerpt = select("Du drehst an der Lampe.", world)

    assert lamp.id in ids(excerpt.detailed)


def test_relations_need_one_end_among_the_starting_points() -> None:
    world = extended_world()
    far = EntityLink(sid("l-sword-guild"), w.SWORD, w.GUILD, RelationKind.RELATED_TO)

    excerpt = select(world=replace(world, links=(*world.links, far)))

    kept = ids(excerpt.links)
    # The sword is only a neighbour, the guild is not selected at all.
    assert far.id not in kept
    assert set(kept) == {
        sid("l-maren-tavern"), sid("l-wirt-tavern"),
        sid("l-maren-sword"), sid("l-tavern-lamp"),
    }


def test_facts_belong_to_no_entry_or_to_a_detailed_one() -> None:
    kept = ids(select().facts)

    assert sid("f-global") in kept and sid("f-wirt-secret") in kept
    assert sid("f-capital-far") not in kept


def test_the_fact_limit_keeps_the_newest() -> None:
    world = extended_world()
    facts = tuple(Fact(sid(f"f{n}"), f"Tatsache {n}.") for n in range(4))

    excerpt = select(world=replace(world, facts=facts, knowledge=()), max_facts=2)

    assert ids(excerpt.facts) == (sid("f2"), sid("f3"))
    assert excerpt.truncated and not excerpt.register_truncated


def test_the_detail_limit_keeps_player_scene_then_names_then_head_nouns() -> None:
    world = extended_world()
    lamp = WorldEntity(sid("wall-lamp"), EntityKind.ITEM, LAMP)
    world = replace(world, entities=(*world.entities, lamp))
    narration = "Alma nimmt die Lampe."

    three = select(narration, world, max_detailed=3)
    four = select(narration, world, max_detailed=4)

    assert set(ids(three.detailed)) == {w.MAREN, w.TAVERN, w.ALMA}
    # The head noun also matches the old oil lamp, which stands first in the world.
    assert set(ids(four.detailed)) == {w.MAREN, w.TAVERN, w.ALMA, w.LAMP}
    assert three.truncated and not three.register_truncated


def test_the_register_limit_keeps_the_chosen_ones_then_the_newest() -> None:
    excerpt = select(max_detailed=5, max_register=6)

    # The five chosen ones plus the newest of the rest, still in world order.
    assert ids(excerpt.register) == (
        w.MAREN, w.WIRT, w.TAVERN, w.SWORD, w.LAMP, JUG
    )
    assert excerpt.truncated and excerpt.register_truncated


def test_a_relation_to_an_end_outside_the_register_is_dropped() -> None:
    excerpt = select(max_detailed=2, max_register=2)

    assert ids(excerpt.register) == (w.MAREN, w.TAVERN)
    assert ids(excerpt.links) == (sid("l-maren-tavern"),)


def test_the_default_limits() -> None:
    limits = ExtractionExcerptLimits()

    assert (limits.max_detailed, limits.max_facts, limits.max_register) == (15, 20, 100)


def test_the_register_cannot_be_smaller_than_the_details() -> None:
    with pytest.raises(ValueError):
        ExtractionExcerptLimits(max_detailed=3, max_register=2)
