"""The actions of the goals page over HTTP, with their status codes."""

from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from story_game.api.dependencies import get_current_initiator
from story_game.application import RunInitiator
from tests.api.test_api import (
    MemoryGameStore,
    active_run_id,
    build_dependencies,
    dev_identity_app,
)


@pytest.fixture
def app_and_store():
    store = MemoryGameStore()
    return dev_identity_app(build_dependencies(store)), store


@pytest.fixture
def client(app_and_store) -> Iterator[TestClient]:
    with TestClient(app_and_store[0]) as test_client:
        yield test_client


def game(client: TestClient, run_id: str) -> dict:
    return client.get(f"/api/v1/runs/{run_id}").json()["game_state"]


def act(client, run_id, goal_id, action, revision):
    return client.post(
        f"/api/v1/runs/{run_id}/goals/{goal_id}/{action}",
        json={"base_revision": revision},
    )


def quest_of(client) -> tuple[str, str, int]:
    run_id = active_run_id(client)
    state = game(client, run_id)
    (goal,) = state["world"]["goals"]
    return run_id, goal["id"], state["revision"]


def test_the_quest_is_abandoned_and_reopened(client: TestClient) -> None:
    run_id, goal_id, revision = quest_of(client)

    abandoned = act(client, run_id, goal_id, "abandon", revision)

    assert abandoned.status_code == 200, abandoned.text
    state = abandoned.json()
    assert state["revision"] == revision + 1
    (goal,) = state["world"]["goals"]
    assert (goal["status"], goal["ended_at"]) == ("abandoned", 1)

    reopened = act(client, run_id, goal_id, "reopen", state["revision"])

    assert reopened.status_code == 200, reopened.text
    (goal,) = reopened.json()["world"]["goals"]
    assert (goal["status"], goal["ended_at"]) == ("open", None)


def _refused(response, status: int, code: str) -> None:
    assert (response.status_code, response.json()["error"]) == (status, code), (
        response.text
    )


def test_each_refusal_has_its_status_and_code(client: TestClient, app_and_store) -> None:
    run_id, goal_id, revision = quest_of(client)

    _refused(act(client, run_id, uuid4(), "abandon", revision), 404, "goal_not_found")
    _refused(
        act(client, run_id, goal_id, "abandon", revision + 5), 409, "revision_conflict"
    )
    _refused(act(client, run_id, goal_id, "reopen", revision), 409, "goal_not_ended")
    revision = act(client, run_id, goal_id, "abandon", revision).json()["revision"]
    _refused(act(client, run_id, goal_id, "abandon", revision), 409, "goal_not_open")

    app_and_store[0].dependency_overrides[get_current_initiator] = lambda: RunInitiator(
        "https://elsewhere.example", "stranger"
    )
    _refused(act(client, run_id, goal_id, "reopen", revision), 403, "not_a_run_member")


def test_quests_switched_off_refuse_the_actions(client: TestClient) -> None:
    run_id, goal_id, revision = quest_of(client)
    state = game(client, run_id)
    profile = state["configuration"]["prompt_profile"]
    profile.pop("control_mode")
    updated = client.patch(
        f"/api/v1/runs/{run_id}/configuration",
        json={
            "base_revision": revision,
            "language": "de",
            "prompt_profile": profile,
            "quests_enabled": False,
        },
    )
    assert updated.status_code == 200, updated.text

    _refused(
        act(client, run_id, goal_id, "abandon", updated.json()["revision"]),
        409,
        "quests_disabled",
    )
