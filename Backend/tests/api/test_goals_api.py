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


def propose(client, run_id, revision, **body):
    return client.post(
        f"/api/v1/runs/{run_id}/main-quest/proposals",
        json={"base_revision": revision, **body},
    )


ONE_STAGE = [{"text": "Oben stehen", "target": 1}]


def start(
    client, run_id, revision, title="Den Turm besteigen", description="Oben.",
    stages=ONE_STAGE,
):
    return client.post(
        f"/api/v1/runs/{run_id}/main-quest",
        json={
            "base_revision": revision,
            "title": title,
            "description": description,
            "stages": stages,
        },
    )


def test_a_new_quest_is_proposed_and_started(client: TestClient) -> None:
    run_id, goal_id, revision = quest_of(client)
    revision = act(client, run_id, goal_id, "abandon", revision).json()["revision"]

    proposed = propose(client, run_id, revision, rejected_titles=["Fliehen"])

    assert proposed.status_code == 200, proposed.text
    assert proposed.json() == {
        "title": "[Test] Nächste Quest",
        "description": "[Test] Ziel der Quest.",
        "stages": [{"text": "[Test] Nächste Quest", "target": 1}],
    }
    assert game(client, run_id)["revision"] == revision
    assert propose(client, run_id, revision).status_code == 200

    stages = [{"text": " Stufen zählen ", "target": 3}, *ONE_STAGE]
    started = start(
        client, run_id, revision, title="  Den Turm besteigen ", stages=stages
    )

    assert started.status_code == 200, started.text
    assert started.json()["revision"] == revision + 1
    new = started.json()["world"]["goals"][-1]
    assert (new["title"], new["description"], new["status"]) == (
        "Den Turm besteigen",
        "Oben.",
        "open",
    )
    assert new["stages"] == [
        {"text": "Stufen zählen", "target": 3, "entries": []},
        {"text": "Oben stehen", "target": 1, "entries": []},
    ]


def test_a_new_quest_is_refused_with_its_code(
    client: TestClient, app_and_store
) -> None:
    run_id, goal_id, revision = quest_of(client)

    _refused(propose(client, run_id, revision), 409, "main_quest_already_open")
    _refused(start(client, run_id, revision), 409, "main_quest_already_open")
    _refused(propose(client, run_id, revision + 5), 409, "revision_conflict")
    revision = act(client, run_id, goal_id, "abandon", revision).json()["revision"]
    for title, description in [
        ("   ", "Oben."),
        ("T" * 121, "Oben."),
        ("Turm", "  "),
        ("Turm", "B" * 1001),
    ]:
        refused = start(client, run_id, revision, title, description)
        assert refused.status_code == 422, refused.text
    for stages in (
        [],
        ONE_STAGE * 4,
        [{"text": "  ", "target": 1}],
        [{"text": "Oben", "target": 0}],
        [{"text": "Oben", "target": 6}],
    ):
        _refused(
            start(client, run_id, revision, stages=stages), 422, "goal_stages_invalid"
        )
    too_long = [{"text": "E" * 201, "target": 1}]
    assert start(client, run_id, revision, stages=too_long).status_code == 422
    for titles in (["x"] * 11, ["T" * 121]):
        refused = propose(client, run_id, revision, rejected_titles=titles)
        assert refused.status_code == 422, refused.text
    assert start(client, run_id, revision, "T" * 120, "B" * 1000).status_code == 200

    app_and_store[0].dependency_overrides[get_current_initiator] = lambda: RunInitiator(
        "https://elsewhere.example", "stranger"
    )
    _refused(propose(client, run_id, revision), 403, "not_a_run_member")
    _refused(start(client, run_id, revision), 403, "not_a_run_member")
