"""The default wiring of the world-change approval, with every rule."""

from __future__ import annotations

from typing import Callable

from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.world_approval.apply_changes import ApplyChanges
from story_game.application.world_approval.approve_goals import ApproveGoals
from story_game.application.world_approval.approve_tidying import ApproveTidying
from story_game.application.world_approval.approve_knowledge import (
    ApproveKnowledge,
)
from story_game.application.world_approval.resolve_knowledge import (
    ResolveKnowledge,
)
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
)
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChanges,
)
from story_game.application.world_approval.assign_references import AssignReferences
from story_game.application.world_approval.build_changes import BuildChanges
from story_game.application.world_approval.build_entity_changes import (
    BuildEntityChanges,
)
from story_game.application.world_approval.check_item_deactivations import (
    CheckItemDeactivations,
)
from story_game.application.world_approval.fill_character_profile import (
    FillCharacterProfile,
)
from story_game.application.world_approval.find_body_part_items import (
    FindBodyPartItems,
)
from story_game.application.world_approval.find_equal_entry import FindEqualEntry
from story_game.application.world_approval.find_no_things import FindNoThings
from story_game.application.world_approval.find_returning_items import (
    FindReturningItems,
)
from story_game.application.world_approval.find_only_mentioned_items import (
    FindOnlyMentionedItems,
)
from story_game.application.world_approval.follow_scene import FollowScene
from story_game.application.world_approval.group_changes import GroupChanges
from story_game.application.world_approval.keep_item_in_use import KeepItemInUse
from story_game.application.world_approval.keep_last_location import KeepLastLocation
from story_game.application.world_approval.place_new_items import PlaceNewItems
from story_game.application.world_approval.translate_item_places import (
    TranslateItemPlaces,
)
from story_game.application.world_approval.keep_one_whereabouts import (
    KeepOneWhereabouts,
)
from story_game.application.world_approval.name_characters import NameCharacters
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectDuplicateEntities,
)
from story_game.application.world_approval.replace_text_handles import (
    ReplaceTextHandles,
)
from story_game.application.world_approval.report_changes import ReportChanges
from story_game.application.world_approval.report_cleaned_items import (
    ReportCleanedItems,
)
from story_game.application.world_approval.scene_item_expiry import (
    SceneItemExpiryPolicy,
)
from story_game.application.world_approval.scene_fact_expiry import (
    SceneFactExpiryPolicy,
)
from story_game.domain import StableId


def build_approve_world_changes(
    new_id: Callable[[], StableId] = StableId.new,
    diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    *,
    text_handles: ReplaceTextHandles | None = ReplaceTextHandles(),
    body_parts: FindBodyPartItems | None = FindBodyPartItems(),
    deactivations: CheckItemDeactivations | None = CheckItemDeactivations(
        ApplyConditionChanges()
    ),
    redirect_duplicates: RedirectDuplicateEntities | None = RedirectDuplicateEntities(),
    no_things: FindNoThings | None = FindNoThings(),
    follow_scene: FollowScene | None = FollowScene(),
    last_location: KeepLastLocation | None = KeepLastLocation(),
    equal_entry: FindEqualEntry | None = FindEqualEntry(),
    scene_fact_expiry: SceneFactExpiryPolicy | None = SceneFactExpiryPolicy(),
    condition_changes: ApplyConditionChanges = ApplyConditionChanges(),
    fill_profile: FillCharacterProfile = FillCharacterProfile(),
    name_characters: NameCharacters | None = NameCharacters(),
    one_whereabouts: KeepOneWhereabouts | None = KeepOneWhereabouts(),
    only_mentioned: FindOnlyMentionedItems | None = FindOnlyMentionedItems(),
    scene_item_expiry: SceneItemExpiryPolicy | None = SceneItemExpiryPolicy(),
    returning_items: FindReturningItems | None = FindReturningItems(),
    item_places: type[TranslateItemPlaces] | None = TranslateItemPlaces,
    place_new_items: type[PlaceNewItems] | None = PlaceNewItems,
) -> ApproveWorldChanges:
    """Wire the steps with their rules.

    The game uses all rules (``story-turn`` rule 4). Passing ``None`` leaves a
    rule out of this wiring, another object replaces it.
    """
    return ApproveWorldChanges(
        AssignReferences(
            new_id,
            text_handles,
            body_parts,
            deactivations,
            redirect_duplicates,
            no_things,
            follow_scene,
            name_characters,
            only_mentioned,
            returning_items,
        ),
        BuildChanges(new_id, BuildEntityChanges(condition_changes, fill_profile)),
        None if item_places is None else item_places(new_id),
        one_whereabouts,
        GroupChanges(last_location),
        ApplyChanges(
            equal_entry,
            scene_fact_expiry,
            None if place_new_items is None else place_new_items(new_id),
            scene_item_expiry,
            None if deactivations is None else KeepItemInUse(),
        ),
        ReportChanges(diagnostics, ReportCleanedItems(diagnostics)),
        ApproveKnowledge(ResolveKnowledge(), DeriveFactVisibility()),
        ApproveGoals(diagnostics),
        ApproveTidying(diagnostics),
    )


__all__ = ["build_approve_world_changes"]
