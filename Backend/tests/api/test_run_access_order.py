"""Which rejection a run endpoint answers when several apply at once.

Order: unknown run, not a member, not active, turn in progress, stale revision.
"""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from story_game.application.player_input import NewPlayerInput
from story_game.domain import GameRole, GameRunMember, StableId
from tests.api.test_api import (  # noqa: F401 - reused helpers and fixtures
    DEV_ISSUER,
    DEV_SUBJECT,
    MemoryGameStore,
    active_run_id,
    client,
    play_turn_and_wait,
    start_draft_run,
    store,
)

NOT_FOUND = (404, "not_found")
DENIED = (403, "not_a_run_member")
NOT_ACTIVE = (409, "run_not_active")
IN_PROGRESS = (409, "turn_in_progress")
STALE = (409, "revision_conflict")

_PROFILE = {
    "genre": "science_fiction",
    "tone": "serious",
    "prose_style": "descriptive",
    "perspective": "third_person_omniscient",
    "pacing": "slow",
    "length": "long",
    "player_agency": "guided",
    "consequence": "forgiving",
    "challenge": "narrative",
    "content_profile": "family",
}


def _rejection(response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]


def _leave(store: MemoryGameStore, run_id: str) -> None:
    """Remove the caller from the run."""
    run = store.runs[StableId(UUID(run_id))]
    store.runs[run.id] = replace(
        run, members=(GameRunMember("https://other", "other", GameRole.OWNER),)
    )


def _pend(store: MemoryGameStore, run_id: str) -> None:
    store.inputs.create_pending(
        NewPlayerInput(
            StableId.new(), StableId(UUID(run_id)), DEV_ISSUER, DEV_SUBJECT, "Läuft."
        )
    )


def _revision(store: MemoryGameStore, run_id: str) -> int:
    return store.runs[StableId(UUID(run_id))].current_revision.value


def test_loading_a_run(client: TestClient, store: MemoryGameStore) -> None:
    run_id = active_run_id(client)

    assert _rejection(client.get(f"/api/v1/runs/{uuid4()}")) == NOT_FOUND
    _leave(store, run_id)
    assert _rejection(client.get(f"/api/v1/runs/{run_id}")) == DENIED


def test_reading_a_stored_input(client: TestClient, store: MemoryGameStore) -> None:
    run_id = active_run_id(client)
    missing = f"/inputs/{uuid4()}"

    assert _rejection(client.get(f"/api/v1/runs/{uuid4()}{missing}")) == NOT_FOUND
    assert _rejection(client.get(f"/api/v1/runs/{run_id}{missing}")) == NOT_FOUND
    _leave(store, run_id)
    assert _rejection(client.get(f"/api/v1/runs/{run_id}{missing}")) == DENIED


def test_submitting_a_turn(client: TestClient, store: MemoryGameStore) -> None:
    draft = start_draft_run(client)["game_run"]["id"]
    active = active_run_id(client)
    body = {"player_input": "Ich öffne die Tür."}

    def submit(run_id: str) -> tuple[int, str]:
        return _rejection(client.post(f"/api/v1/runs/{run_id}/turns", json=body))

    assert submit(str(uuid4())) == NOT_FOUND
    _pend(store, draft)
    assert submit(draft) == NOT_ACTIVE
    _pend(store, active)
    assert submit(active) == IN_PROGRESS
    _leave(store, draft)
    assert submit(draft) == DENIED


def test_replaying_an_input(client: TestClient, store: MemoryGameStore) -> None:
    draft = start_draft_run(client)["game_run"]["id"]
    active = active_run_id(client)
    done = play_turn_and_wait(client, active)["input_id"]

    def replay(run_id: str, input_id: str) -> tuple[int, str]:
        url = f"/api/v1/runs/{run_id}/inputs/{input_id}/replay"
        return _rejection(client.post(url, json={}))

    assert replay(str(uuid4()), done) == NOT_FOUND
    assert replay(draft, str(uuid4())) == NOT_ACTIVE
    _pend(store, active)
    assert replay(active, done) == IN_PROGRESS
    _leave(store, draft)
    assert replay(draft, str(uuid4())) == DENIED


def test_changing_the_configuration(client: TestClient, store: MemoryGameStore) -> None:
    run_id = start_draft_run(client)["game_run"]["id"]

    def change(target: str, base_revision: int, **profile: str) -> tuple[int, str]:
        payload = {
            "base_revision": base_revision,
            "language": "de",
            "prompt_profile": {**_PROFILE, **profile},
        }
        return _rejection(
            client.patch(f"/api/v1/runs/{target}/configuration", json=payload)
        )

    assert change(str(uuid4()), 7) == NOT_FOUND
    assert change(run_id, 7) == STALE
    _leave(store, run_id)
    assert change(run_id, 7) == DENIED
    assert change(run_id, 1, genre="unbekannt") == DENIED
    assert change(run_id, 1) == DENIED
    assert _revision(store, run_id) == 1


def test_editing_a_character(client: TestClient, store: MemoryGameStore) -> None:
    run_id = active_run_id(client)

    def edit(target: str, base_revision: int) -> tuple[int, str]:
        url = f"/api/v1/runs/{target}/characters/{uuid4()}"
        return _rejection(client.patch(url, json={"base_revision": base_revision}))

    assert edit(str(uuid4()), 7) == NOT_FOUND
    assert edit(run_id, 7) == STALE
    _pend(store, run_id)
    assert edit(run_id, 1) == IN_PROGRESS
    _leave(store, run_id)
    assert edit(run_id, 7) == DENIED
    assert edit(run_id, 1) == DENIED
    assert _revision(store, run_id) == 1
