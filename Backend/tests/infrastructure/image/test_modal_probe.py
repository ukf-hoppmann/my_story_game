"""The check of a Modal account's token."""

from __future__ import annotations

import httpx
import pytest

from story_game.application.image_accounts import ImageAccountCheck
from story_game.infrastructure.configuration import ModalAccount, ModalCredentials
from story_game.infrastructure.image import ModalAccountProbe

ACCOUNT = ModalAccount("a", "A", "https://a.modal.run", ModalCredentials("k", "s"))


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (401, "modal-http: invalid credentials", ImageAccountCheck.REJECTED),
        (404, '{"detail":"Not Found"}', ImageAccountCheck.VALID),
        (404, "modal-http: invalid function call", ImageAccountCheck.UNREACHABLE),
        (503, "", ImageAccountCheck.UNREACHABLE),
    ],
)
def test_the_answer_decides(status: int, body: str, expected: ImageAccountCheck) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer k.s"
        return httpx.Response(status, text=body)

    client = httpx.Client(transport=httpx.MockTransport(answer))

    assert ModalAccountProbe(lambda: (ACCOUNT,), client).check("a") is expected


def test_no_answer_is_unreachable() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("zu spät")

    client = httpx.Client(transport=httpx.MockTransport(fail))

    assert ModalAccountProbe(lambda: (ACCOUNT,), client).check("a") is ImageAccountCheck.UNREACHABLE
