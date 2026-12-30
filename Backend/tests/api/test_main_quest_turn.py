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

from story_game.application import Failure, Success  # noqa: E402
from story_game.application.initialization_models import (  # noqa: E402
    ProposedMainQuest,
)
from story_game.application.llm import (  # noqa: E402
    LLMError,
    LLMErrorKind,
    MainQuestAchievement,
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


def reached() -> MainQuestVerdict:
    """Fills the only stage of the simple quest."""
    return MainQuestVerdict(
        MainQuestOutcome.OPEN,
        achieved=(MainQuestAchievement("[Test] Zugprosa.", "s1", "Am Ziel"),),
    )


class Model:
    """Both main-quest calls; the test decides what the check answers next.

    The first derivation belongs to the game start (the draft's proposal); with
    ``start_fails`` it fails both times, so the game has no quest.
    """

    def __init__(self, start_fails: bool = False) -> None:
        self.start_fails = start_fails
        self.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        self.checks = []
        self.derivations = []

    def check(self, call):
        self.checks.append(call.request)
        return Success(self.verdict)

    def derive(self, call):
        self.derivations.append(call.request)
        if self.start_fails and len(self.derivations) <= 2:
            return Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
        if len(self.derivations) == 1:
            return Success(
                ProposedMainQuest("[Test] Quest", "[Test] Ziel der Quest.")
            )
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
        model.verdict = reached()

        ending = play_turn_and_wait(client, run_id, "Ich gehe weiter.")

        assert ending["status"] == "done", ending
        assert summary(client, run_id) == [("[Test] Quest", "completed", None, 2)]
        assert len(model.derivations) == 1

        model.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        again = replay(client, run_id, ending["input_id"])
        assert again.status_code == 202, again.text
        assert wait_for_input(client, run_id, ending["input_id"])["status"] == "done"

        assert summary(client, run_id) == [("[Test] Quest", "open", None, None)]


def _act(client: TestClient, run_id: str, goal_id: str, action: str):
    revision = client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"]
    return client.post(
        f"/api/v1/runs/{run_id}/goals/{goal_id}/{action}",
        json={"base_revision": revision},
    )


def _start(client: TestClient, run_id: str):
    revision = client.get(f"/api/v1/runs/{run_id}").json()["game_state"]["revision"]
    return client.post(
        f"/api/v1/runs/{run_id}/main-quest",
        json={
            "base_revision": revision,
            "title": "Die nächste Quest",
            "description": "Sie ist erfüllt.",
            "stages": [{"text": "Die nächste Quest", "target": 1}],
        },
    )


def test_a_game_with_quests_from_start_to_the_goals_page(postgres_store) -> None:  # noqa: F811
    with playing(postgres_store) as (client, run_id, model):
        model.verdict = reached()
        play_turn_and_wait(client, run_id)
        model.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        assert _start(client, run_id).status_code == 200
        first, second = goals(client, run_id)
        assert (first["status"], second["status"]) == ("completed", "open")

        refused = _act(client, run_id, first["id"], "reopen")
        assert refused.json()["error"] == "main_quest_already_open"
        refused = _act(client, run_id, second["id"], "check")
        assert refused.json()["error"] == "goal_nothing_to_check"

        abandoned = _act(client, run_id, second["id"], "abandon")
        assert abandoned.status_code == 200, abandoned.text
        reopened = _act(client, run_id, first["id"], "reopen")
        assert reopened.status_code == 200, reopened.text
        assert summary(client, run_id) == [
            ("[Test] Quest", "open", None, None),
            ("Die nächste Quest", "abandoned", 1, 1),
        ]

        still_open = _act(client, run_id, first["id"], "check")
        assert still_open.status_code == 200, still_open.text
        body = still_open.json()
        assert (body["outcome"], body["quote"]) == ("open", None)
        assert body["game_state"]["revision"] == reopened.json()["revision"]

        model.verdict = MainQuestVerdict(MainQuestOutcome.FAILED, "[Test] Zugprosa.")
        ended = _act(client, run_id, first["id"], "check")
        body = ended.json()
        assert (body["outcome"], body["quote"]) == ("failed", "[Test] Zugprosa.")
        assert body["game_state"]["revision"] == reopened.json()["revision"] + 1
        assert summary(client, run_id)[0] == ("[Test] Quest", "failed", None, 1)
        # Neither the check nor the next turn asks for another quest.
        model.verdict = MainQuestVerdict(MainQuestOutcome.OPEN)
        play_turn_and_wait(client, run_id)
        assert [item["status"] for item in goals(client, run_id)] == [
            "failed",
            "abandoned",
        ]
        assert len(model.derivations) == 1


def test_a_game_without_quests_asks_for_none(postgres_store) -> None:  # noqa: F811
    store, connections = postgres_store
    store.inputs = PostgresPlayerInputStore(connections)
    model = Model()
    dependencies = build_dependencies(
        store, main_quest_check_port=model, main_quest_derivation_port=model
    )
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            proposal = client.post(
                "/api/v1/runs/proposals",
                json={
                    "initial_prompt": "Ein Licht brennt.",
                    "control_mode": "director",
                    "quests_enabled": False,
                },
            ).json()
            draft = client.post(
                "/api/v1/runs", json={"proposal_id": proposal["proposal_id"]}
            )
            assert draft.status_code == 201, draft.text
            run_ids.append(draft.json()["game_run"]["id"])
            started = client.post(f"/api/v1/runs/{run_ids[0]}/playthroughs").json()
            run_id = started["game_run"]["id"]
            run_ids.insert(0, run_id)

            assert play_turn_and_wait(client, run_id)["status"] == "done"

            assert goals(client, run_id) == []
            assert (model.checks, model.derivations) == ([], [])
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))
