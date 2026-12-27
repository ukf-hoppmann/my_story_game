"""Stages from the first turn to the reopened quest, from HTTP to PostgreSQL.

The walkthrough of the spec with invented content; only the model is replaced.
"""

from __future__ import annotations

from uuid import UUID

import pytest

pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from story_game.application import Success  # noqa: E402
from story_game.application.llm import (  # noqa: E402
    MainQuestAchievement,
    MainQuestOutcome,
    MainQuestVerdict,
    StoryGenerationData,
)
from story_game.domain import StableId  # noqa: E402
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresPlayerInputStore,
)
from tests.api.test_api import (  # noqa: E402
    build_dependencies,
    dev_identity_app,
    play_turn_and_wait,
    start_draft_run,
)
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    postgres_store,
)


def prose(turn: int) -> str:
    return f"Abschnitt {turn}: Die Müllerin nickt dir zu."


class Story:
    def __init__(self) -> None:
        self.turn = 0

    def generate(self, call):
        self.turn += 1
        return Success(StoryGenerationData(prose(self.turn), ()))


class Check:
    def __init__(self) -> None:
        self.answer: tuple[tuple[str, str, int], ...] = ()

    def check(self, call):
        return Success(
            MainQuestVerdict(
                MainQuestOutcome.OPEN,
                achieved=tuple(
                    MainQuestAchievement(prose(turn), stage, name)
                    for stage, name, turn in self.answer
                ),
            )
        )


def _quest(client: TestClient, run_id: str) -> tuple[dict, int]:
    state = client.get(f"/api/v1/runs/{run_id}").json()["game_state"]
    return state["world"]["goals"][0], state["revision"]


def _counted(quest: dict) -> list[list[tuple[str, int]]]:
    return [
        [(entry["name"], entry["counted_at"]) for entry in stage["entries"]]
        for stage in quest["stages"]
    ]


def test_the_errands_are_counted_until_the_quest_is_complete(postgres_store) -> None:  # noqa: F811
    store, connections = postgres_store
    store.inputs = PostgresPlayerInputStore(connections)
    check = Check()
    dependencies = build_dependencies(
        store, story_port=Story(), main_quest_check_port=check
    )
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            draft = start_draft_run(client)["game_run"]["id"]
            run_ids.append(draft)
            run_id = client.post(f"/api/v1/runs/{draft}/playthroughs").json()[
                "game_run"
            ]["id"]
            run_ids.insert(0, run_id)
            quest, revision = _quest(client, run_id)
            changed = client.post(
                f"/api/v1/runs/{run_id}/goals/{quest['id']}/stages",
                json={
                    "base_revision": revision,
                    "stages": [
                        {"text": "Einen kleinen Auftrag erledigen", "target": 3},
                        {"text": "Einen großen Auftrag bekommen", "target": 1},
                    ],
                },
            )
            assert changed.status_code == 200, changed.text

            def turn(*answer):
                check.answer = answer
                assert play_turn_and_wait(client, run_id)["status"] == "done"
                quest, _ = _quest(client, run_id)
                assert quest["status"] == "open"
                return _counted(quest)

            fence = ("Zaun repariert", 2)
            assert turn() == [[], []]
            assert turn(("s1", "Zaun repariert", 2)) == [[fence], []]
            # The wage for the fence is not a second errand.
            assert turn(("s1", "Zaun repariert", 3)) == [[fence], []]
            assert turn(("s1", "Dach gedeckt", 4), ("s1", "Brunnen gesäubert", 4)) == [
                [fence, ("Dach gedeckt", 4)],
                [],
            ]
            errands = [fence, ("Dach gedeckt", 4)]
            assert turn(("s2", "Geleit zugesagt", 5)) == [
                errands,
                [("Geleit zugesagt", 5)],
            ]

            # The missed errand stands in the narration of turn 3.
            check.answer = (("s1", "Mehl geliefert", 3),)
            quest, revision = _quest(client, run_id)
            checked = client.post(
                f"/api/v1/runs/{run_id}/goals/{quest['id']}/check",
                json={"base_revision": revision},
            ).json()
            assert checked["outcome"] == "completed"
            assert checked["counted"] == [
                {"stage": 0, "name": "Mehl geliefert", "turn": 3, "quote": prose(3)}
            ]
            quest, revision = _quest(client, run_id)
            assert (quest["status"], quest["ended_at"]) == ("completed", 5)
            assert _counted(quest)[0] == [*errands, ("Mehl geliefert", 3)]

            reopened = client.post(
                f"/api/v1/runs/{run_id}/goals/{quest['id']}/reopen",
                json={"base_revision": revision},
            )
            assert reopened.status_code == 200, reopened.text
            quest, _ = _quest(client, run_id)
            assert quest["status"] == "open"
            # Counted last: the promise of turn 5.
            assert _counted(quest) == [[*errands, ("Mehl geliefert", 3)], []]
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))
