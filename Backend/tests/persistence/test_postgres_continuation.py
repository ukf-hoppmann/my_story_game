"""A turn without player input through the whole chain: HTTP API to PostgreSQL."""

from __future__ import annotations

from uuid import UUID

import pytest

pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from story_game.domain import StableId  # noqa: E402
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresPlayerInputStore,
)
from tests.api.test_api import (  # noqa: E402
    build_dependencies,
    dev_identity_app,
    replay,
    start_draft_run,
    wait_for_input,
)
from tests.api.test_api_continuation import RecordingStoryPort, continue_story  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    postgres_store,
)


def test_continuation_turns_are_stored_summarized_and_retold(postgres_store) -> None:  # noqa: F811
    store, connections = postgres_store
    store.inputs = PostgresPlayerInputStore(connections)
    port = RecordingStoryPort()
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(build_dependencies(store, story_port=port))) as client:
            draft_id = start_draft_run(client)["game_run"]["id"]
            run_ids.append(draft_id)
            playthrough = client.post(f"/api/v1/runs/{draft_id}/playthroughs").json()
            run_id = playthrough["game_run"]["id"]
            run_ids.insert(0, run_id)
            first = continue_story(client, run_id)
            second = continue_story(client, run_id)
            spoken = client.post(
                f"/api/v1/runs/{run_id}/turns", json={"player_input": "Ich winke."}
            ).json()
            wait_for_input(client, run_id, spoken["input_id"])
            # The fourth turn completes the summary window.
            fourth = continue_story(client, run_id)

            assert [first["status"], second["status"], fourth["status"]] == ["done"] * 3
            story = client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["story"]
            assert [turn["player_input"] for turn in story["turns"]] == [
                None,
                None,
                "Ich winke.",
                None,
            ]
            assert [item["through_sequence"] for item in story["summaries"]] == [4]
            assert fourth["result"]["summary_failed"] is False

            again = replay(client, run_id, second["input_id"])
            assert again.json()["input_id"] == second["input_id"]
            retold = wait_for_input(client, run_id, second["input_id"])
            assert (retold["status"], retold["text"]) == ("done", None)
            assert port.requests[-1].user_prompt is None
            assert "Spieler:" not in port.requests[-1].story_state

            changed = replay(client, run_id, second["input_id"], {"player_input": "Ich rufe."})
            new_id = changed.json()["input_id"]
            assert wait_for_input(client, run_id, new_id)["text"] == "Ich rufe."
            turns = store.load_state(StableId(UUID(run_id))).story.turns
            assert [turn.player_input for turn in turns] == [None, "Ich rufe."]
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))
