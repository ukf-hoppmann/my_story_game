"""The actions of the goals page over HTTP, with their status codes."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from story_game.api.dependencies import get_current_initiator
from story_game.application import RunInitiator
from story_game.domain import (
    GoalStage,
    GoalStageEntry,
    StableId,
    StateRevision,
    StorySequence,
)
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


def _stages(client, run_id, goal_id, revision, stages):
    return client.post(
        f"/api/v1/runs/{run_id}/goals/{goal_id}/stages",
        json={"base_revision": revision, "stages": stages},
    )


def test_stages_are_changed_and_refused_with_their_codes(client: TestClient) -> None:
    run_id, goal_id, revision = quest_of(client)

    _refused(
        _stages(client, run_id, goal_id, revision, []), 422, "goal_stages_invalid"
    )
    _refused(
        _stages(
            client, run_id, goal_id, revision,
            [{"text": "A", "target": 1, "keeps": 4}],
        ),
        422,
        "goal_stages_invalid",
    )
    changed = _stages(
        client, run_id, goal_id, revision,
        [
            {"text": "Aufträge", "target": 3, "keeps": None},
            {"text": "Geleit", "target": 1, "keeps": None},
        ],
    )

    assert changed.status_code == 200, changed.text
    (goal,) = changed.json()["world"]["goals"]
    assert [(s["text"], s["target"]) for s in goal["stages"]] == [
        ("Aufträge", 3),
        ("Geleit", 1),
    ]
    revision = changed.json()["revision"]
    _refused(
        client.post(
            f"/api/v1/runs/{run_id}/goals/{goal_id}/stages/0/entries/0/remove",
            json={"base_revision": revision},
        ),
        404,
        "goal_entry_not_found",
    )


def test_a_change_that_would_complete_the_quest_is_refused(
    client: TestClient, app_and_store
) -> None:
    run_id, goal_id, revision = quest_of(client)
    store = app_and_store[1]
    history = store.states[StableId(UUID(run_id))]
    state = history[StateRevision(revision)]
    (goal,) = state.world.goals
    counted = replace(
        goal,
        stages=(
            GoalStage("A", 2, (GoalStageEntry("x", StorySequence(1)),)),
        ),
    )
    history[StateRevision(revision)] = replace(
        state, world=replace(state.world, goals=(counted,))
    )

    _refused(
        _stages(client, run_id, goal_id, revision, [{"text": "A", "target": 1, "keeps": 0}]),
        409,
        "goal_stages_complete",
    )
    removed = client.post(
        f"/api/v1/runs/{run_id}/goals/{goal_id}/stages/0/entries/0/remove",
        json={"base_revision": revision},
    )
    assert removed.status_code == 200, removed.text
    assert removed.json()["world"]["goals"][0]["stages"][0]["entries"] == []
