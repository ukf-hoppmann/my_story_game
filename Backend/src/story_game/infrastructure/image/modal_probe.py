"""Ask Modal whether it accepts an account's proxy token (``ImageAccountProbe``).

Modal's proxy refuses a wrong token itself. An accepted request is passed on
to the image service, which Modal may have to start for it.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx

from story_game.application.image_accounts import ImageAccountCheck, ImageAccountProbe
from story_game.infrastructure.configuration import AppConfigurationError, ModalAccount

_TIMEOUT_SECONDS = 60.0


class ModalAccountProbe(ImageAccountProbe):
    def __init__(
        self,
        load_accounts: Callable[[], tuple[ModalAccount, ...]],
        http_client: httpx.Client,
    ) -> None:
        self._load_accounts = load_accounts
        self._http = http_client

    def check(self, account_id: str) -> ImageAccountCheck:
        try:
            accounts = self._load_accounts()
        except AppConfigurationError:
            return ImageAccountCheck.UNREACHABLE
        account = next((a for a in accounts if a.account_id == account_id), None)
        if account is None or not account.readable:
            return ImageAccountCheck.UNREACHABLE
        try:
            response = self._http.get(
                f"{account.url}/",
                headers={"Authorization": f"Bearer {account.credentials.bearer}"},
                timeout=_TIMEOUT_SECONDS,
            )
        except (httpx.HTTPError, httpx.InvalidURL, UnicodeError):
            return ImageAccountCheck.UNREACHABLE
        if response.status_code in (401, 403):
            return ImageAccountCheck.REJECTED
        # Modal answers itself ("modal-http: ...") when no service is at the address.
        if response.status_code >= 500 or response.text.startswith("modal-http:"):
            return ImageAccountCheck.UNREACHABLE
        return ImageAccountCheck.VALID


__all__ = ["ModalAccountProbe"]
