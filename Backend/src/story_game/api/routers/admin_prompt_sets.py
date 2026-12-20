"""Admin endpoints for the prompt sets: which prompt text is active (role ``admin`` only)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from story_game.api.auth import VerifiedCaller
from story_game.api.dependencies import ApiDependencies, get_api_dependencies, require_admin
from story_game.api.results import unwrap
from story_game.api.schemas.admin_prompt_sets import (
    PromptSetModel,
    PromptSetsOverviewModel,
    SelectPromptSetRequestModel,
)
from story_game.application.prompt_sets import (
    ListPromptSetsRequest,
    PromptSetOperations,
    PromptSetOverview,
    SelectPromptSetRequest,
)

router = APIRouter(prefix="/api/v1/admin/prompt-sets", tags=["admin-prompt-sets"])

_PACKAGE_ID = "story.base"
_PACKAGE_VERSION = "1"


def _operations(dependencies: ApiDependencies) -> PromptSetOperations:
    if dependencies.prompt_sets is None:
        raise RuntimeError("Die Prompt-Satz-Verwaltung wurde nicht initialisiert")
    return dependencies.prompt_sets


def _to_model(overview: PromptSetOverview) -> PromptSetsOverviewModel:
    return PromptSetsOverviewModel(
        active=overview.active,
        sets=[
            PromptSetModel(
                label=item.label,
                is_active=item.is_active,
                missing_options=list(item.missing_options),
            )
            for item in overview.sets
        ],
    )


@router.get(
    "",
    response_model=PromptSetsOverviewModel,
    summary="List the prompt sets of the package version and the active one",
)
def list_prompt_sets(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> PromptSetsOverviewModel:
    overview = unwrap(
        _operations(dependencies).list.apply(ListPromptSetsRequest(_PACKAGE_ID, _PACKAGE_VERSION))
    )
    return _to_model(overview)


@router.put(
    "",
    response_model=PromptSetsOverviewModel,
    summary="Make one prompt set the active one for every game",
)
def select_prompt_set(
    payload: SelectPromptSetRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> PromptSetsOverviewModel:
    overview = unwrap(
        _operations(dependencies).select.apply(
            SelectPromptSetRequest(
                _PACKAGE_ID,
                _PACKAGE_VERSION,
                payload.label,
                admin.username or admin.initiator.subject,
            )
        )
    )
    return _to_model(overview)
