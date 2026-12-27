"""The main quest during a game, from the HTTP API to PostgreSQL.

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
from story_game.application.initialization_models import (  # noqa: E402
    ProposedMainQuest,
)
from story_game.application.llm import (  # noqa: E402
    MainQuestOutcome,
    MainQuestVerdict,
)
from story_game.domain import StableId  # noqa: E402
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresPlayerInputStore,
)
from tests.api.test_api import (  # noqa: E402
    build_dependencies,
    dev_identity_app,
    play_turn_and_wait,
    replay,
    start_draft_run,
    wait_for_input,
)
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    postgres_store,
)


class Model:
    """Both main-quest calls; the test decides what the check answers next."""

    def __init__(self) -> None:
        self.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        self.checks = []
        self.derivations = []

    def check(self, call):
        self.checks.append(call.request)
        return Success(self.verdict)

    def derive(self, call):
        self.derivations.append(call.request)
        return Success(ProposedMainQuest("Die nächste Quest", "Sie ist erfüllt."))


@contextmanager
def playing(postgres, **run_options) -> Iterator[tuple[TestClient, str, Model]]:
    """A started game; its runs are deleted afterwards."""
    store, connections = postgres
    store.inputs = PostgresPlayerInputStore(connections)
    model = Model()
    dependencies = build_dependencies(
        store, main_quest_check_port=model, main_quest_derivation_port=model
    )
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            draft_id = start_draft_run(client, **run_options)["game_run"]["id"]
            run_ids.append(draft_id)
            started = client.post(f"/api/v1/runs/{draft_id}/playthroughs")
            assert started.status_code == 201, started.text
            run_id = started.json()["game_run"]["id"]
            run_ids.insert(0, run_id)
            yield client, run_id, model
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))


def goals(client: TestClient, run_id: str) -> list[dict]:
    return client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["world"]["goals"]


def summary(client: TestClient, run_id: str) -> list[tuple]:
    return [
        (item["title"], item["status"], item["started_at"], item["ended_at"])
        for item in goals(client, run_id)
    ]


def test_retelling_from_before_the_end_of_a_quest_restores_it(postgres_store) -> None:  # noqa: F811
    with playing(postgres_store) as (client, run_id, model):
        assert summary(client, run_id) == [("[Test] Quest", "open", None, None)]
        play_turn_and_wait(client, run_id, "Ich sehe mich um.")
        model.verdict = MainQuestVerdict(MainQuestOutcome.COMPLETED, "[Test] Zugprosa.")

        ending = play_turn_and_wait(client, run_id, "Ich gehe weiter.")

        assert ending["status"] == "done", ending
        assert summary(client, run_id) == [
            ("[Test] Quest", "completed", None, 2),
            ("Die nächste Quest", "open", 2, None),
        ]

        model.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        again = replay(client, run_id, ending["input_id"])
        assert again.status_code == 202, again.text
        assert wait_for_input(client, run_id, ending["input_id"])["status"] == "done"

        assert summary(client, run_id) == [("[Test] Quest", "open", None, None)]
