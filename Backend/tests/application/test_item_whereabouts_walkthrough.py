"""The invented game of the STORY-024 spec, through the real approval.

Start and five turns; after every step each active item has exactly one
whereabouts.
"""

from __future__ import annotations

from story_game.application.contracts import Success
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateItemType,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.world_approval.approve_story_turn_changes import (
    ApproveStoryTurnChangesRequest,
    build_approve_story_turn_changes,
)
from story_game.domain import (
    EntityKind,
    GameState,
    RelationKind,
    StateRevision,
    WorldState,
)
from tests.application import turn_context_world as context
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate

CHARACTER, LOCATION, ITEM = EntityKind.CHARACTER, EntityKind.LOCATION, EntityKind.ITEM
POSSESSES, LOCATED = RelationKind.POSSESSES, RelationKind.LOCATED_IN


def thing(ref: str, label: str, **more) -> CandidateEntity:
    more.setdefault("item_type", CandidateItemType.THING)
    return CandidateEntity(ref, ITEM, label, **more)


START = opening_candidate(
    entities=(
        CandidateEntity("jorin", CHARACTER, "Jorin"),
        CandidateEntity("wirt", CHARACTER, "Wirt"),
        CandidateEntity("haendlerin", CHARACTER, "Händlerin"),
        thing("becher", "Becher"),
        thing("dolch", "Dolch"),
        thing("liste", "Liste"),
        thing("tisch", "Tisch", item_type=CandidateItemType.SCENERY),
    ),
    links=(
        CandidateLink("jorin", "becher", POSSESSES),
        CandidateLink("jorin", "dolch", POSSESSES),
        CandidateLink("wirt", "liste", POSSESSES),
        CandidateLink("haendlerin", "liste", POSSESSES),
    ),
    scene_refs=("Die Schenke", "tisch"),
)


class Game:
    def __init__(self) -> None:
        self._numbers = iter(range(1000))
        new_id = lambda: sid(f"walk-{next(self._numbers)}")  # noqa: E731
        self.world: WorldState = (
            build_approve_initial_world(new_id)
            .apply(ApproveInitialWorldRequest(START, "Jorin sitzt in der Schenke."))
            .data
        )
        self._approve = build_approve_story_turn_changes(new_id)

    def entity(self, label: str):
        (found,) = [e for e in self.world.entities if e.label == label]
        return found

    def turn(self, narration: str, build) -> None:
        """Approve the candidate ``build`` writes with the handles of this turn."""
        excerpt = build_extraction_excerpt_selection().apply(
            SelectExtractionExcerptRequest(
                self.world, (self.entity("Jorin").id,), narration
            )
        )
        assert isinstance(excerpt, Success)
        projection = extraction_projection(excerpt.data)
        handles = {value: key for key, value in projection.entity_handles.items()}
        links = {value: key for key, value in projection.link_handles.items()}

        def e(label: str) -> str:
            return handles[self.entity(label).id]

        def link(label: str) -> CandidateRemoval:
            item = self.entity(label).id
            (found,) = [
                each
                for each in self.world.active_links
                if each.kind is POSSESSES and each.target_id == item
            ]
            return CandidateRemoval(links[found.id])

        state = GameState(
            sid("run"), StateRevision(1), context.configuration(), self.world,
            context.story(),
        )
        result = self._approve.apply(
            ApproveStoryTurnChangesRequest(
                state,
                ExtractedTurnChanges(build(e, link), projection),
                narration=narration,
            )
        )
        assert isinstance(result, Success), result
        for operation in result.data.approved.changes:
            self.world = self.world.apply_operation(operation)

    def whereabouts(self) -> dict[str, list[tuple[str, str]]]:
        names = {entity.id: entity.label for entity in self.world.entities}
        items = {e.id: e.label for e in self.world.active_entities if e.kind is ITEM}
        found: dict[str, list[tuple[str, str]]] = {label: [] for label in items.values()}
        for each in self.world.active_links:
            if each.kind is LOCATED and each.source_id in items:
                found[items[each.source_id]].append(("located_in", names[each.target_id]))
            elif each.target_id in items and each.kind in (
                POSSESSES,
                RelationKind.CONTAINS,
            ):
                found[items[each.target_id]].append(
                    (each.kind.value, names[each.source_id])
                )
        return found

    def scene(self) -> str:
        return self.world.entity(self.world.primary_scene_location()).label


JORIN = [("possesses", "Jorin")]
MERCHANT = [("possesses", "Händlerin")]


def assert_one_whereabouts_each(game: Game) -> None:
    for label, places in game.whereabouts().items():
        assert len(places) == 1, (label, places)


def test_the_walkthrough_of_the_spec() -> None:
    game = Game()
    assert game.scene() == "Die Schenke"
    assert game.whereabouts() == {"Becher": JORIN, "Dolch": JORIN, "Liste": MERCHANT}

    # Turn 1: the ownerships removed, the new places unknown.
    game.turn(
        "Jorin steht auf.",
        lambda e, link: TurnChangeCandidate(
            removed_links=(link("Becher"), link("Dolch")),
            added_links=(
                CandidateLink(e("Becher"), "irgendwo", LOCATED),
                CandidateLink(e("Dolch"), "anderswo", LOCATED),
            ),
        ),
    )
    assert game.whereabouts() == {"Becher": JORIN, "Dolch": JORIN, "Liste": MERCHANT}

    # Turn 2: the cup put down and used up, everyone goes to the guild.
    game.turn(
        "Jorin stellt den Becher ab und geht in die Gilde.",
        lambda e, link: TurnChangeCandidate(
            new_entities=(CandidateEntity("gilde", LOCATION, "Die Gilde"),),
            entity_updates=(
                CandidateEntityUpdate(
                    e("Becher"),
                    new_conditions=(
                        CandidateCondition("abgestellt", CandidateLifetime.MOMENTARY),
                    ),
                ),
            ),
            removed_links=(link("Becher"),),
            added_links=(CandidateLink(e("Becher"), e("Die Schenke"), LOCATED),),
            deactivated_entities=(CandidateRemoval(e("Becher")),),
            scene=(CandidateSceneReference("gilde"),),
        ),
    )
    assert game.scene() == "Die Gilde"
    assert game.entity("Becher").inactive_at is not None
    assert game.whereabouts() == {"Dolch": JORIN, "Liste": MERCHANT}

    # Turn 3: a new pouch with wrong references, bread only spoken of.
    narration = "Ein Beutel liegt da. „Morgen bringe ich dir Brot“, sagt der Wirt."
    game.turn(
        narration,
        lambda e, link: TurnChangeCandidate(
            new_entities=(
                thing("beutel", "Beutel", evidence="Ein Beutel liegt da."),
                thing("brot", "Brot"),
            ),
            added_links=(CandidateLink("niemand", "beutel", POSSESSES),),
        ),
    )
    assert game.whereabouts() == {
        "Dolch": JORIN,
        "Liste": MERCHANT,
        "Beutel": [("located_in", "Die Gilde")],
    }

    # Turn 4: the pouch first to Jorin, then to the innkeeper, nothing removed.
    game.turn(
        "Jorin hebt den Beutel auf und reicht ihn dem Wirt.",
        lambda e, link: TurnChangeCandidate(
            added_links=(
                CandidateLink(e("Jorin"), e("Beutel"), POSSESSES),
                CandidateLink(e("Wirt"), e("Beutel"), POSSESSES),
            ),
        ),
    )
    assert game.whereabouts()["Beutel"] == [("possesses", "Wirt")]
    assert_one_whereabouts_each(game)

    # Turn 5: back in the tavern, a "new" cup.
    cup = game.entity("Becher").id
    game.turn(
        "Zurück in der Schenke steht noch der Becher.",
        lambda e, link: TurnChangeCandidate(
            new_entities=(thing("tasse", "Becher"),),
            scene=(CandidateSceneReference(e("Die Schenke")),),
        ),
    )
    assert game.entity("Becher").id == cup
    assert game.entity("Becher").inactive_at is None
    assert game.whereabouts()["Becher"] == [("located_in", "Die Schenke")]
    assert_one_whereabouts_each(game)
