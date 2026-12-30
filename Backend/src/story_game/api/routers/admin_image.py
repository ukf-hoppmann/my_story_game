"""Admin endpoints for the image catalog, setting, and account (role ``admin``)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import SecretStr

from story_game.application.authentication import VerifiedCaller
from story_game.api.dependencies import ApiDependencies, get_api_dependencies, require_admin
from story_game.api.results import OperationFailed, unwrap
from story_game.api.schemas.admin_image import (
    ImageAccountCheckModel,
    ImageAccountModel,
    ImageAccountsModel,
    ImageCatalogImportResultModel,
    ImageCatalogModel,
    ImageGenerationSettingFieldsModel,
    ImageGenerationSettingHistoryModel,
    ImageGenerationSettingResponseModel,
    ImageGenerationSettingVersionModel,
    ImageLoraModel,
    ImageModelModel,
    ImportImageCatalogRequestModel,
    SaveImageAccountRequestModel,
    SavedImageAccountModel,
    SelectImageAccountRequestModel,
    SelectedLoraModel,
    SkippedCatalogEntryModel,
)
from story_game.application.image_accounts import (
    CheckImageAccountRequest,
    CreateImageAccountRequest,
    GetImageAccountsRequest,
    ImageAccountDetails,
    ImageAccountSaved,
    ImageAccountOperations,
    ImageAccountsView,
    SelectImageAccountRequest,
    UpdateImageAccountRequest,
)
from story_game.application.image_catalog import (
    GetImageGenerationSettingRequest,
    ImageCatalogOperations,
    ImageGenerationSetting,
    ImageGenerationSettingVersion,
    ImageLoraEntry,
    ImageModelEntry,
    ImportImageCatalogRequest,
    ListImageCatalogRequest,
    ListImageGenerationSettingHistoryRequest,
    SelectedLora,
    UpdateImageGenerationSettingRequest,
)
from story_game.application.scene_image import SceneImageError, SceneImageErrorKind

router = APIRouter(prefix="/api/v1/admin/image", tags=["admin-image"])


def _operations(dependencies: ApiDependencies) -> ImageCatalogOperations:
    if dependencies.image_catalog is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Die Bildverwaltung ist nicht eingerichtet",
        )
    return dependencies.image_catalog


def _accounts(dependencies: ApiDependencies) -> ImageAccountOperations:
    if dependencies.image_accounts is None:
        raise OperationFailed(
            SceneImageError(
                SceneImageErrorKind.DISABLED,
                "Szenenbilder sind in dieser Installation nicht aktiviert.",
            )
        )
    return dependencies.image_accounts


def _editor(caller: VerifiedCaller) -> str:
    return caller.username or caller.initiator.subject


def _model(entry: ImageModelEntry) -> ImageModelModel:
    return ImageModelModel(
        key=entry.key,
        name=entry.name,
        adapter_name=entry.adapter_name,
        prompt_style=entry.prompt_style,
        lora_kind=entry.lora_kind,
        steps=entry.steps,
        guidance=entry.guidance,
        capabilities=list(entry.capabilities),
    )


def _lora(entry: ImageLoraEntry) -> ImageLoraModel:
    return ImageLoraModel(
        file=entry.file,
        label=entry.label,
        group=entry.group,
        kind=entry.kind,
        strength=entry.strength,
        min_strength=entry.min_strength,
        max_strength=entry.max_strength,
        trigger_words=list(entry.trigger_words),
        sensitive=entry.sensitive,
        model_keys=list(entry.model_keys),
        description=entry.description,
        assistant_notes=entry.assistant_notes,
        source_name=entry.source_name,
    )


def _version(version: ImageGenerationSettingVersion) -> ImageGenerationSettingVersionModel:
    setting = version.setting
    return ImageGenerationSettingVersionModel(
        version_id=version.version_id.value,
        created_at=version.created_at,
        created_by=version.created_by,
        is_active=version.is_active,
        model_key=setting.model_key,
        loras=[SelectedLoraModel(file=l.file, weight=l.weight, trigger_words=list(l.trigger_words)) for l in setting.loras],
        max_loras=setting.max_loras,
        refine_enabled=setting.refine_enabled,
        refine_model_key=setting.refine_model_key,
        refine_strength=setting.refine_strength,
        negative_prompt=setting.negative_prompt,
        refine_negative_prompt=setting.refine_negative_prompt,
    )


def _accounts_model(view: ImageAccountsView) -> ImageAccountsModel:
    selection = view.selection
    return ImageAccountsModel(
        accounts=[
            ImageAccountModel(
                account_id=account.account_id,
                label=account.label,
                editable=account.editable,
                readable=account.readable,
            )
            for account in view.accounts
        ],
        active_account_id=view.active_account_id,
        updated_at=None if selection is None else selection.updated_at,
        updated_by=None if selection is None else selection.updated_by,
        can_edit=view.can_edit,
    )


def _details(payload: SaveImageAccountRequestModel) -> ImageAccountDetails:
    def value(secret: SecretStr | None) -> str | None:
        return None if secret is None else secret.get_secret_value()

    return ImageAccountDetails(
        payload.label, value(payload.url), value(payload.key), value(payload.secret)
    )


def _saved_model(saved: ImageAccountSaved) -> SavedImageAccountModel:
    return SavedImageAccountModel(
        account_id=saved.account_id,
        accounts=_accounts_model(saved.view),
        check=saved.check,
    )


@router.get(
    "/catalog",
    response_model=ImageCatalogModel,
    summary="List the imported image models and LoRAs",
)
def read_catalog(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageCatalogModel:
    view = unwrap(_operations(dependencies).list.apply(ListImageCatalogRequest()))
    return ImageCatalogModel(
        models=[_model(m) for m in view.models], loras=[_lora(l) for l in view.loras]
    )


@router.post(
    "/catalog/import",
    response_model=ImageCatalogImportResultModel,
    summary="Import a catalog file; entries missing from the file stay, entries not used are listed",
)
def import_catalog(
    payload: ImportImageCatalogRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageCatalogImportResultModel:
    imported = unwrap(
        _operations(dependencies).import_catalog.apply(
            ImportImageCatalogRequest(payload.toml, _editor(admin))
        )
    )
    counts = imported.counts
    return ImageCatalogImportResultModel(
        models_added=counts.models_added,
        models_updated=counts.models_updated,
        loras_added=counts.loras_added,
        loras_updated=counts.loras_updated,
        skipped=[
            SkippedCatalogEntryModel(kind=s.kind, key=s.key, reason=s.reason)
            for s in imported.skipped
        ],
    )


@router.get(
    "/setting",
    response_model=ImageGenerationSettingResponseModel,
    summary="Read the active image-generation setting, or null while none was saved",
)
def read_setting(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageGenerationSettingResponseModel:
    active = unwrap(_operations(dependencies).get_setting.apply(GetImageGenerationSettingRequest()))
    return ImageGenerationSettingResponseModel(setting=None if active is None else _version(active))


@router.put(
    "/setting",
    response_model=ImageGenerationSettingVersionModel,
    summary="Save the image-generation setting as its new active version",
)
def update_setting(
    payload: ImageGenerationSettingFieldsModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageGenerationSettingVersionModel:
    version = unwrap(
        _operations(dependencies).update_setting.apply(
            UpdateImageGenerationSettingRequest(
                ImageGenerationSetting(
                    model_key=payload.model_key,
                    loras=tuple(SelectedLora(l.file, l.weight, tuple(l.trigger_words)) for l in payload.loras),
                    max_loras=payload.max_loras,
                    refine_enabled=payload.refine_enabled,
                    refine_model_key=payload.refine_model_key,
                    refine_strength=payload.refine_strength,
                    negative_prompt=payload.negative_prompt,
                    refine_negative_prompt=payload.refine_negative_prompt,
                ),
                _editor(admin),
            )
        )
    )
    return _version(version)


@router.get(
    "/setting/history",
    response_model=ImageGenerationSettingHistoryModel,
    summary="List every version of the image-generation setting, newest first",
)
def setting_history(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageGenerationSettingHistoryModel:
    versions = unwrap(
        _operations(dependencies).setting_history.apply(ListImageGenerationSettingHistoryRequest())
    )
    return ImageGenerationSettingHistoryModel(versions=[_version(v) for v in versions])


@router.get(
    "/accounts",
    response_model=ImageAccountsModel,
    summary="List the accounts at the image provider and the one that renders new images",
)
def read_accounts(
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageAccountsModel:
    return _accounts_model(unwrap(_accounts(dependencies).get.apply(GetImageAccountsRequest())))


@router.put(
    "/accounts/active",
    response_model=ImageAccountsModel,
    summary="Select the account that renders new images of all games",
)
def select_account(
    payload: SelectImageAccountRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageAccountsModel:
    return _accounts_model(
        unwrap(
            _accounts(dependencies).select.apply(
                SelectImageAccountRequest(payload.account_id, _editor(admin))
            )
        )
    )


@router.post(
    "/accounts",
    response_model=SavedImageAccountModel,
    status_code=status.HTTP_201_CREATED,
    summary="Enter a new image account and check its token",
)
def create_account(
    payload: SaveImageAccountRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> SavedImageAccountModel:
    request = CreateImageAccountRequest(_details(payload))
    return _saved_model(unwrap(_accounts(dependencies).create.apply(request)))


@router.put(
    "/accounts/{account_id}",
    response_model=SavedImageAccountModel,
    summary="Change an entered image account and check its token",
)
def update_account(
    account_id: str,
    payload: SaveImageAccountRequestModel,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> SavedImageAccountModel:
    request = UpdateImageAccountRequest(account_id, _details(payload))
    return _saved_model(unwrap(_accounts(dependencies).update.apply(request)))


@router.post(
    "/accounts/{account_id}/check",
    response_model=ImageAccountCheckModel,
    summary="Ask the image provider whether it accepts an account's token",
)
def check_account(
    account_id: str,
    dependencies: Annotated[ApiDependencies, Depends(get_api_dependencies)],
    _admin: Annotated[VerifiedCaller, Depends(require_admin)],
) -> ImageAccountCheckModel:
    result = _accounts(dependencies).check.apply(CheckImageAccountRequest(account_id))
    return ImageAccountCheckModel(status=unwrap(result))
