"""``POST …/turns`` with ``player_input: null`` lets the story continue."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from story_game.application import Failure
from story_game.application.llm import LLMError, LLMErrorKind
from tests.api.llm_doubles import FakeStoryGenerationPort
from tests.api.test_api import (  # noqa: F401 - fixtures
    MemoryGameStore,
    active_run_id,
    build_dependencies,
    client,
    dev_identity_app,
    replay,
    store,
    wait_for_input,
)


class RecordingStoryPort(FakeStoryGenerationPort):
    def __init__(self) -> None:
        super().__init__()
        self.requests = []

    def generate(self, call):
        self.requests.append(call.request)
        return super().generate(call)


class SwitchableStoryPort(RecordingStoryPort):
    failing = False

    def generate(self, call):
        if self.failing:
            return Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
        return super().generate(call)


def continue_story(client: TestClient, run_id: str) -> dict:
    accepted = client.post(f"/api/v1/runs/{run_id}/turns", json={"player_input": None})
    assert accepted.status_code == 202, accepted.text
    return wait_for_input(client, run_id, accepted.json()["input_id"])


def _turns(client: TestClient, run_id: str) -> list[dict]:
    return client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["story"]["turns"]


def test_the_story_continues_twice_in_a_row_right_after_the_opening(store) -> None:
    port = RecordingStoryPort()
    with TestClient(dev_identity_app(build_dependencies(store, story_port=port))) as client:
        run_id = active_run_id(client)

        first = continue_story(client, run_id)
        second = continue_story(client, run_id)

        assert (first["status"], second["status"]) == ("done", "done")
        assert (first["text"], second["text"]) == (None, None)
        assert [turn["player_input"] for turn in _turns(client, run_id)] == [None, None]
        assert [request.user_prompt for request in port.requests] == [None, None]
        assert all(request.continuation_instruction for request in port.requests)
        assert "Spieler:" not in port.requests[1].story_state


@pytest.mark.parametrize(
    "body", [{}, {"player_input": ""}, {"player_input": "   "}], ids=["missing", "empty", "blank"]
)
def test_a_missing_or_empty_input_is_still_rejected(client: TestClient, store, body) -> None:
    run_id = active_run_id(client)

    response = client.post(f"/api/v1/runs/{run_id}/turns", json=body)

    assert response.status_code == 422, response.text
    assert store.inputs.inputs == {}


def test_a_failed_continuation_stays_visible_and_can_be_repeated(store) -> None:
    port = SwitchableStoryPort()
    with TestClient(dev_identity_app(build_dependencies(store, story_port=port))) as client:
        run_id = active_run_id(client)
        port.failing = True

        failed = continue_story(client, run_id)

        open_input = client.get(f"/api/v1/runs/{run_id}").json()["open_input"]
        assert (failed["status"], failed["text"]) == ("failed", None)
        assert (open_input["input_id"], open_input["text"]) == (failed["input_id"], None)

        port.failing = False
        again = replay(client, run_id, failed["input_id"])

        assert again.json()["input_id"] == failed["input_id"]
        assert wait_for_input(client, run_id, failed["input_id"])["status"] == "done"
        assert [turn["player_input"] for turn in _turns(client, run_id)] == [None]


def test_a_continuation_turn_is_retold_unchanged_or_with_an_own_input(store) -> None:
    port = RecordingStoryPort()
    with TestClient(dev_identity_app(build_dependencies(store, story_port=port))) as client:
        run_id = active_run_id(client)
        first = continue_story(client, run_id)

        unchanged = replay(client, run_id, first["input_id"])

        assert unchanged.json()["input_id"] == first["input_id"]
        assert wait_for_input(client, run_id, first["input_id"])["text"] is None
        assert port.requests[-1].user_prompt is None

        changed = replay(client, run_id, first["input_id"], {"player_input": "Ich winke."})

        new_id = changed.json()["input_id"]
        assert new_id != first["input_id"]
        assert wait_for_input(client, run_id, new_id)["text"] == "Ich winke."
        assert [turn["player_input"] for turn in _turns(client, run_id)] == ["Ich winke."]
