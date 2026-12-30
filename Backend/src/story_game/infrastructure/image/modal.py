"""Modal GPU service adapter for scene images (``SceneImageRenderer``).

Wire format (Modal web endpoints behind a proxy auth token):

* ``POST {url}/generate`` with ``{prompt, seed, width, height, model?,
  loras?, negative_prompt?}`` returns the image bytes. ``loras`` is a list of
  ``{file, weight}`` and is sent only when the plan has some; Modal applies a
  LoRA only to a model of the same kind.
* The optional refine stage is the same endpoint with ``image`` (base64 of
  the first stage), ``image_strength`` (closeness to the input — the inverse
  of how much the refine may change), ``refine_model`` and the short prompt.

Every request names the account it is rendered with; both stages go to its
address with its token. Settings and accounts are resolved per call, so a new
account or a rotated token takes effect without a restart. Provider objects
and status codes stay in here.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from typing import Any

import httpx

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.scene_image import (
    ImageGenError,
    ImageGenErrorKind,
    ImageRenderRequest,
    RenderedImage,
    SceneImageRenderer,
)
from story_game.infrastructure.configuration import (
    AppConfigurationError,
    ModalAccount,
    ModalSettings,
)


class ModalSceneImageRenderer(SceneImageRenderer):
    def __init__(
        self,
        resolve_settings: Callable[[], ModalSettings],
        load_accounts: Callable[[], tuple[ModalAccount, ...]],
        http_client: httpx.Client | None = None,
    ) -> None:
        self._resolve_settings = resolve_settings
        self._load_accounts = load_accounts
        self._http = http_client or httpx.Client()

    def close(self) -> None:
        self._http.close()

    def render(
        self, request: ImageRenderRequest
    ) -> OperationResult[RenderedImage, ImageGenError]:
        found = self._account(request.account_id)
        if isinstance(found, Failure):
            return found
        account = found.data
        timeout = self._resolve_settings().timeout_seconds
        body: dict[str, Any] = {
            "prompt": request.prompt,
            "seed": request.seed,
            "width": request.width,
            "height": request.height,
        }
        if request.model:
            body["model"] = request.model
        if request.loras:
            body["loras"] = [{"file": lora.file, "weight": lora.weight} for lora in request.loras]
        if request.negative_prompt:
            body["negative_prompt"] = request.negative_prompt
        first = self._generate(account, timeout, body)
        if isinstance(first, Failure) or request.refinement is None:
            return first

        refinement = request.refinement
        refine_body: dict[str, Any] = {
            "prompt": refinement.prompt,
            "seed": request.seed,
            "image": base64.b64encode(first.data.data).decode("ascii"),
            "image_strength": round(1 - refinement.strength, 3),
        }
        if refinement.model:
            refine_body["refine_model"] = refinement.model
        if refinement.negative_prompt:
            refine_body["negative_prompt"] = refinement.negative_prompt
        return self._generate(account, timeout, refine_body)

    def _account(self, account_id: str | None) -> OperationResult[ModalAccount, ImageGenError]:
        if account_id is None:
            return _failure(
                ImageGenErrorKind.CONFIGURATION,
                "Es ist kein Modal-Konto eingerichtet (scene_image.secrets.toml).",
            )
        try:
            accounts = self._load_accounts()
        except AppConfigurationError:
            return _failure(
                ImageGenErrorKind.CONFIGURATION,
                "Die Modal-Konten konnten nicht gelesen werden (scene_image.secrets.toml).",
            )
        for account in accounts:
            if account.account_id == account_id:
                if not account.readable:
                    return _failure(
                        ImageGenErrorKind.CONFIGURATION,
                        f"Die Zugangsdaten von „{account.label}“ sind nicht lesbar; "
                        "bitte neu eingeben.",
                    )
                return Success(account)
        return _failure(
            ImageGenErrorKind.CONFIGURATION,
            f"Das Modal-Konto „{account_id}“ fehlt (scene_image.secrets.toml).",
        )

    def _generate(
        self, account: ModalAccount, timeout_seconds: float, body: dict[str, Any]
    ) -> OperationResult[RenderedImage, ImageGenError]:
        response = self._send(
            lambda: self._http.post(
                f"{account.url}/generate",
                json=body,
                headers={"Authorization": f"Bearer {account.credentials.bearer}"},
                timeout=timeout_seconds,
            )
        )
        if isinstance(response, Failure):
            return response
        content_type = response.data.headers.get("content-type", "").split(";")[0].strip()
        if not response.data.content or not content_type.startswith("image/"):
            return _failure(
                ImageGenErrorKind.INVALID_RESPONSE, "Modal hat kein Bild geliefert."
            )
        return Success(RenderedImage(response.data.content, content_type))

    def _send(
        self, call: Callable[[], httpx.Response]
    ) -> OperationResult[httpx.Response, ImageGenError]:
        try:
            response = call()
        except httpx.TimeoutException:
            return _failure(ImageGenErrorKind.TIMEOUT, "Modal hat nicht rechtzeitig geantwortet.")
        except httpx.HTTPError:
            return _failure(ImageGenErrorKind.UNAVAILABLE, "Modal ist nicht erreichbar.")
        status = response.status_code
        if status in (401, 403):
            return _failure(
                ImageGenErrorKind.AUTHENTICATION, "Modal hat das Zugangstoken abgelehnt."
            )
        if 400 <= status < 500:
            return _failure(
                ImageGenErrorKind.INVALID_REQUEST, f"Modal hat die Anfrage abgelehnt ({status})."
            )
        if status >= 500:
            return _failure(
                ImageGenErrorKind.UNAVAILABLE, f"Modal meldet einen Fehler ({status})."
            )
        return Success(response)


def _failure(kind: ImageGenErrorKind, message: str) -> Failure[ImageGenError]:
    return Failure(ImageGenError(kind, message))


__all__ = ["ModalSceneImageRenderer"]
