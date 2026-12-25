"""Canonical revisioned state for one game run."""

from __future__ import annotations

from dataclasses import dataclass, replace

from .changes import ApprovedChangeSet, StateOperation
from .configuration import GameConfiguration
from .errors import ChangeRejectedError, InvalidReferenceError, RevisionConflictError
from .game_run import GameRunMember
from .story import StorySummarySegment, StoryState, StoryTurn
from .value_objects import ActorRole, StableId, StateRevision
from .world import WorldState


@dataclass(frozen=True, slots=True)
class GameState:
    """Canonical state advanced only from an explicitly expected revision."""

    run_id: StableId
    revision: StateRevision
    configuration: GameConfiguration
    world: WorldState
    story: StoryState

    def validate_members(self, members: tuple[GameRunMember, ...]) -> None:
        """Validate every bound controlled entity against this revision's world."""
        for member in members:
            for entity_id in member.controlled_entity_ids:
                try:
                    player = self.world.entity(entity_id)
                except InvalidReferenceError as error:
                    raise InvalidReferenceError(
                        "Eine Mitgliedschaft verweist auf eine unbekannte Spielfigur"
                    ) from error
                if player.actor is None or player.actor.role is not ActorRole.PLAYER:
                    raise InvalidReferenceError(
                        "Eine Mitgliedschaft muss auf einen Spielercharakter zeigen"
                    )

    def apply(self, changes: ApprovedChangeSet) -> GameState:
        """Apply approved world operations as one non-story revision."""
        updated = self._apply_approved(changes)
        return replace(updated, revision=self.revision.next())

    def reconfigure(
        self,
        configuration: GameConfiguration,
        *,
        base_revision: StateRevision,
    ) -> GameState:
        """Create a state-only revision without inventing a StoryTurn."""
        self._require_revision(base_revision)
        return replace(
            self,
            revision=self.revision.next(),
            configuration=configuration,
        )

    def rewound_to(self, target: GameState) -> GameState:
        """Create the next revision as a copy of an older revision of this run.

        World and story come from ``target``; the configuration and the
        characters the user edited stay the current ones, so a rewind never
        undoes a settings change or a correction. No StoryTurn is invented.
        """
        if target.run_id != self.run_id or target.revision.value >= self.revision.value:
            raise ChangeRejectedError(
                "Zurückgespult werden kann nur auf eine ältere Revision desselben Runs"
            )
        return replace(
            target,
            revision=self.revision.next(),
            configuration=self.configuration,
            world=target.world.with_user_edits_of(self.world),
        )

    def complete_turn(
        self,
        changes: ApprovedChangeSet,
        turn: StoryTurn,
        new_summary_segment: StorySummarySegment | None,
    ) -> GameState:
        """Apply approved world changes and the completed prose turn together."""
        if turn.based_on_revision != self.revision:
            raise RevisionConflictError(
                "Der StoryTurn basiert nicht auf der aktuellen State-Revision"
            )
        if turn.resulting_revision != self.revision.next():
            raise ChangeRejectedError(
                "Der StoryTurn muss zur direkt folgenden State-Revision führen"
            )
        if changes.base_revision != self.revision:
            raise RevisionConflictError(
                "Der Änderungssatz basiert nicht auf der aktuellen State-Revision"
            )
        updated = self._apply_operations(changes.changes)
        story = updated.story.add_turn(turn, new_summary_segment)
        return replace(updated, revision=self.revision.next(), story=story)

    def _apply_approved(self, changes: ApprovedChangeSet) -> GameState:
        if not isinstance(changes, ApprovedChangeSet):
            raise ChangeRejectedError(
                "Der GameState akzeptiert ausschließlich freigegebene Änderungssätze"
            )
        self._require_revision(changes.base_revision)
        return self._apply_operations(changes.changes)

    def _require_revision(self, base_revision: StateRevision) -> None:
        if base_revision != self.revision:
            raise RevisionConflictError(
                "Die Änderung basiert nicht auf der aktuellen State-Revision"
            )

    def _apply_operations(
        self, operations: tuple[StateOperation, ...]
    ) -> GameState:
        current = self
        for operation in operations:
            current = current._apply_operation(operation)
        return current

    def _apply_operation(self, operation: StateOperation) -> GameState:
        return replace(self, world=self.world.apply_operation(operation))
