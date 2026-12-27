"""A new main quest on demand, from the HTTP API to PostgreSQL.

Only the model server is replaced.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

import pytest

pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from story_game.application import Success  # noqa: E402
from story_game.application.llm import (  # noqa: E402
    InitialStoryText,
    MainQuestOutcome,
    MainQuestVerdict,
)
from story_game.domain import StableId  # noqa: E402
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresPlayerInputStore,
)
from tests.api.llm_doubles import (  # noqa: E402
    FakeStoryGenerationPort,
    FakeStoryInitializationPort,
)
from tests.api.test_api import (  # noqa: E402
    build_dependencies,
    dev_identity_app,
    play_turn_and_wait,
    replay,
    start_draft_run,
    wait_for_input,
)
from tests.api.test_main_quest_turn import Model, goals, reached, summary  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    postgres_store,
)


class Narrator(FakeStoryGenerationPort):
    def __init__(self) -> None:
        super().__init__()
        self.worlds: list[str] = []

    def generate(self, call):
        self.worlds.append(call.request.world_state)
        return super().generate(call)


class OpeningWithoutQuest(FakeStoryInitializationPort):
    def generate(self, call):
        return Success(InitialStoryText("[Test] Eröffnungsprosa.", ()))


@contextmanager
def playing(postgres, **ports) -> Iterator[tuple[TestClient, str, Model]]:
    store, connections = postgres
    store.inputs = PostgresPlayerInputStore(connections)
    model = Model()
    dependencies = build_dependencies(
        store,
        main_quest_check_port=model,
        main_quest_derivation_port=model,
        **ports,
    )
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            draft_id = start_draft_run(client)["game_run"]["id"]
            run_ids.append(draft_id)
            started = client.post(f"/api/v1/runs/{draft_id}/playthroughs")
            assert started.status_code == 201, started.text
            run_id = started.json()["game_run"]["id"]
            run_ids.insert(0, run_id)
            yield client, run_id, model
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))


def revision(client: TestClient, run_id: str) -> int:
    return client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"]


def propose(client: TestClient, run_id: str, *rejected: str) -> dict:
    response = client.post(
        f"/api/v1/runs/{run_id}/main-quest/proposals",
        json={
            "base_revision": revision(client, run_id),
            "rejected_titles": list(rejected),
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def start(client: TestClient, run_id: str, quest: dict) -> None:
    response = client.post(
        f"/api/v1/runs/{run_id}/main-quest",
        json={"base_revision": revision(client, run_id), **quest},
    )
    assert response.status_code == 200, response.text


def test_the_next_quest_comes_only_when_the_player_starts_it(
    postgres_store,  # noqa: F811
) -> None:
    narrator = Narrator()
    with playing(postgres_store, story_port=narrator) as (client, run_id, model):
        model.verdict = reached()
        ending = play_turn_and_wait(client, run_id, "Ich gehe weiter.")
        assert ending["status"] == "done", ending
        assert summary(client, run_id) == [("[Test] Quest", "completed", None, 1)]
        model.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)

        play_turn_and_wait(client, run_id, "Ich raste.")

        assert len(model.checks) == 1
        assert model.derivations == []
        before = revision(client, run_id)
        first = propose(client, run_id)
        second = propose(client, run_id, first["title"])
        assert revision(client, run_id) == before
        assert model.derivations[1].ended_quests == (
            "[Test] Quest (erledigt)",
            "Die nächste Quest (abgelehnt)",
        )
        assert model.derivations[1].narration == "[Test] Zugprosa."

        start(client, run_id, {**second, "title": "Den Turm besteigen"})

        assert summary(client, run_id)[1] == ("Den Turm besteigen", "open", 2, None)
        third = play_turn_and_wait(client, run_id, "Ich breche auf.")
        assert "Den Turm besteigen" in narrator.worlds[-1]
        assert len(model.checks) == 2

        # Retold from before the quest was started: it is gone again.
        replayed = replay(client, run_id, ending["input_id"])
        assert replayed.status_code == 202, replayed.text
        assert wait_for_input(client, run_id, ending["input_id"])["status"] == "done"

        assert third["status"] == "done"
        assert [item["title"] for item in goals(client, run_id)] == ["[Test] Quest"]


def test_a_game_that_began_without_a_main_quest_can_start_one(
    postgres_store,  # noqa: F811
) -> None:
    narrator = Narrator()
    with playing(
        postgres_store, story_port=narrator, story_init_port=OpeningWithoutQuest()
    ) as (client, run_id, model):
        assert goals(client, run_id) == []

        start(client, run_id, propose(client, run_id))

        assert model.derivations[0].narration == "[Test] Eröffnungsprosa."
        assert summary(client, run_id) == [("Die nächste Quest", "open", None, None)]
        play_turn_and_wait(client, run_id)
        assert "Die nächste Quest" in narrator.worlds[-1]
        assert len(model.checks) == 1
