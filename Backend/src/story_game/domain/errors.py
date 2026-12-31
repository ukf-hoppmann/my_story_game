"""Errors raised by the storygame domain model."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .value_objects import StableId


class InvariantCode(StrEnum):
    """Stable, text-free identifier of the violated domain invariant.

    The values are logged and counted, so they must not be renamed lightly.
    """

    UNCLASSIFIED = "unclassified"
    DUPLICATE_ID = "duplicate_id"
    ENTITY_ALIAS_DUPLICATE = "entity_alias_duplicate"
    ENTITY_ACTOR_KIND = "entity_actor_kind"
    ENTITY_KIND_CHANGE = "entity_kind_change"
    ENTITY_LABEL_CHANGE = "entity_label_change"
    ENTITY_PROFILE_KIND = "entity_profile_kind"
    ENTITY_PROFILE_CHANGE = "entity_profile_change"
    PROFILE_FIELD_TOO_LONG = "profile_field_too_long"
    ENTITY_UNKNOWN = "entity_unknown"
    LINK_UNKNOWN_ENTITY = "link_unknown_entity"
    LINK_SELF_REFERENCE = "link_self_reference"
    LINK_QUANTITY_NOT_POSITIVE = "link_quantity_not_positive"
    LINK_QUANTITY_KIND = "link_quantity_kind"
    LOCATED_IN_TARGET_NOT_LOCATION = "located_in_target_not_location"
    LOCATED_IN_DUPLICATE = "located_in_duplicate"
    POSSESSES_SOURCE_NOT_ACTOR = "possesses_source_not_actor"
    POSSESSES_TARGET_NOT_ITEM = "possesses_target_not_item"
    POSSESSES_DUPLICATE_OWNER = "possesses_duplicate_owner"
    CONTAINS_LOCATION_IN_ITEM = "contains_location_in_item"
    MEMBER_OF_TARGET_NOT_FACTION = "member_of_target_not_faction"
    KNOWS_REQUIRES_ACTORS = "knows_requires_actors"
    FACT_UNKNOWN_SUBJECT = "fact_unknown_subject"
    FACT_UNKNOWN = "fact_unknown"
    KNOWLEDGE_ACTOR_INVALID = "knowledge_actor_invalid"
    KNOWLEDGE_UNKNOWN_FACT = "knowledge_unknown_fact"
    KNOWLEDGE_DUPLICATE = "knowledge_duplicate"
    KNOWLEDGE_TIME_ORDER = "knowledge_time_order"
    KNOWLEDGE_NOT_KNOWN = "knowledge_not_known"
    GOAL_UNKNOWN_ENTITY = "goal_unknown_entity"
    GOAL_REFERENCE_DUPLICATE = "goal_reference_duplicate"
    GOAL_UNKNOWN = "goal_unknown"
    GOAL_OWNER_NOT_PLAYER = "goal_owner_not_player"
    GOAL_PERIOD_INVALID = "goal_period_invalid"
    GOAL_MAIN_ALREADY_OPEN = "goal_main_already_open"
    GOAL_END_WITHOUT_QUOTE = "goal_end_without_quote"
    GOAL_STAGES_INVALID = "goal_stages_invalid"
    GOAL_COMPLETION_INVALID = "goal_completion_invalid"
    GOAL_STAGE_UNKNOWN = "goal_stage_unknown"
    GOAL_STAGE_FULL = "goal_stage_full"
    GOAL_ENTRY_DUPLICATE = "goal_entry_duplicate"
    GOAL_ENTRY_WITHOUT_QUOTE = "goal_entry_without_quote"
    LINK_UNKNOWN = "link_unknown"
    SCENE_DUPLICATE = "scene_duplicate"
    SCENE_UNKNOWN_ENTITY = "scene_unknown_entity"
    SCENE_NOT_LOCATION = "scene_not_location"
    ALREADY_INACTIVE = "already_inactive"
    NOT_INACTIVE = "not_inactive"
    INACTIVE_REFERENCED = "inactive_referenced"
    SCENE_LOCATION_INACTIVE = "scene_location_inactive"
    DEACTIVATE_NOT_ALLOWED = "deactivate_not_allowed"
    MOMENTARY_FACT = "momentary_fact"


class DomainError(Exception):
    """Base class for expected domain failures."""


class ValidationError(DomainError):
    """A domain object violates one of its invariants.

    ``code`` names the violated invariant, ``subject_id`` the affected object
    (for a link: the link ID). Both are optional so unclassified rejections
    keep working; the message text is unchanged by them.
    """

    def __init__(
        self,
        message: str = "",
        *,
        code: InvariantCode = InvariantCode.UNCLASSIFIED,
        subject_id: StableId | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.subject_id = subject_id


class InvalidReferenceError(ValidationError):
    """A domain object refers to an entity that is not available."""


class RevisionConflictError(DomainError):
    """A change was based on a state revision that is no longer current."""


class ChangeRejectedError(DomainError):
    """A change set was not approved for canonical application."""
