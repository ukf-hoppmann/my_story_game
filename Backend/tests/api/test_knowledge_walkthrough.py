"""Secrets from the start of a game to a rewind, from HTTP to PostgreSQL.

Invented content; only the models are replaced.
"""

from __future__ import annotations

import re
from uuid import UUID

import pytest

pytest.importorskip("psycopg")

from fastapi.testclient import TestClient  # noqa: E402

from story_game.application import StoryGenerationData, Success  # noqa: E402
from story_game.application.llm import (  # noqa: E402
    CandidateEntity,
    CandidateFact,
    CandidateKnowledge,
    CandidateLink,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind, RelationKind, StableId  # noqa: E402
from story_game.infrastructure.persistence.postgres import (  # noqa: E402
    PostgresPlayerInputStore,
)
from tests.api.test_api import (  # noqa: E402
    build_dependencies,
    dev_identity_app,
    play_turn_and_wait,
    replay,
    wait_for_input,
)
from tests.helpers.opening_candidate import opening_candidate  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _delete_run,
    postgres_store,
)

SECRET = "Jonas ist der Erbe."
HIDDEN = "Tessa hat den Brief verbrannt."
OPEN = "Die Halle ist alt."


class Opening:
    def extract(self, call):
        candidate = opening_candidate(
            entities=(
                CandidateEntity("mira", EntityKind.CHARACTER, "Mira"),
                CandidateEntity("jonas", EntityKind.CHARACTER, "Jonas"),
                CandidateEntity("tessa", EntityKind.CHARACTER, "Tessa"),
                CandidateEntity("halle", EntityKind.LOCATION, "Halle"),
            ),
            links=tuple(
                CandidateLink(name, "halle", RelationKind.LOCATED_IN)
                for name in ("mira", "jonas", "tessa")
            ),
            facts=(
                CandidateFact(SECRET, "jonas", secret=True),
                CandidateFact(HIDDEN, None, secret=True),
                CandidateFact(OPEN, None),
            ),
            scene_refs=("halle",),
        )
        return Success(
            TurnChangeCandidate(
                new_entities=candidate.new_entities,
                added_links=candidate.added_links,
                added_facts=candidate.added_facts,
                scene=candidate.scene,
                knowledge=(
                    CandidateKnowledge("jonas", added_fact=0),
                    CandidateKnowledge("tessa", added_fact=1),
                ),
            )
        )


class Turn:
    """``does`` says whether Mira learns or forgets the secret, or neither."""

    def __init__(self) -> None:
        self.does = ""

    def extract(self, call):
        if not self.does:
            return Success(TurnChangeCandidate())
        lines = call.request.world_state.splitlines()
        mira = next(m[1] for line in lines if (m := re.match(r"(e\d+) character Mira", line)))
        fact = next(line.split()[0] for line in lines if f"{SECRET} (wissen:" in line)
        entry = (CandidateKnowledge(mira, fact_handle=fact),)
        if self.does == "forgets":
            return Success(TurnChangeCandidate(forgotten_knowledge=entry))
        return Success(TurnChangeCandidate(knowledge=entry))


class Story:
    def __init__(self) -> None:
        self.world_state = ""

    def generate(self, call):
        self.world_state = call.request.world_state
        return Success(StoryGenerationData("Jonas schweigt.", ()))


def _confirm(client: TestClient, removed: str | None = None) -> dict:
    proposal = client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": "Mira, Jonas und Tessa warten in der Halle.",
            "control_mode": "director",
            "controllable_characters": [],
        },
    ).json()
    decisions = [
        {
            "entity_id": entity["id"],
            "role": "player" if entity["label"] == "Mira" else "npc",
            "removed": entity["label"] == removed,
        }
        for entity in proposal["world"]["entities"]
        if entity["kind"] == "character"
    ]
    confirmed = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "run_name": "Die Halle",
            "character_decisions": decisions,
            "item_decisions": [],
        },
    )
    assert confirmed.status_code == 201, confirmed.text
    return confirmed.json()


def _secrets(
    state: dict,
) -> tuple[dict[str, str], set[tuple[str, str, int, int | None]]]:
    """Per statement its visibility, and who knows what since when and until when."""
    world = state["world"]
    names = {entity["id"]: entity["label"] for entity in world["entities"]}
    statements = {fact["id"]: fact["statement"] for fact in world["facts"]}

    def level(visibility: dict) -> str:
        actor = visibility["actor_id"]
        return visibility["scope"] + (f":{names[actor]}" if actor else "")

    return (
        {fact["statement"]: level(fact["visibility"]) for fact in world["facts"]},
        {
            (
                names[e["actor_id"]],
                statements[e["fact_id"]],
                e["learned_at"],
                e["forgotten_at"],
            )
            for e in world["knowledge"]
        },
    )


AT_START = (
    {SECRET: "actor_known:Jonas", HIDDEN: "actor_known:Tessa", OPEN: "public"},
    {("Jonas", SECRET, 1, None), ("Tessa", HIDDEN, 1, None)},
)


def test_a_secret_from_the_start_until_the_rewind(postgres_store) -> None:  # noqa: F811
    store, connections = postgres_store
    store.inputs = PostgresPlayerInputStore(connections)
    turn, story = Turn(), Story()
    dependencies = build_dependencies(
        store, extraction_port=Opening(), turn_extraction_port=turn, story_port=story
    )
    run_ids: list[str] = []
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            without = _confirm(client, removed="Tessa")
            run_ids.append(without["game_run"]["id"])
            assert _secrets(without["game_state"]) == (
                {SECRET: "actor_known:Jonas", HIDDEN: "director_only", OPEN: "public"},
                {("Jonas", SECRET, 1, None)},
            )

            full = _confirm(client)
            run_ids.append(full["game_run"]["id"])
            assert _secrets(full["game_state"]) == AT_START

            run_id = client.post(
                f"/api/v1/runs/{full['game_run']['id']}/playthroughs"
            ).json()["game_run"]["id"]
            run_ids.insert(0, run_id)

            def state() -> dict:
                return client.get(f"/api/v1/runs/{run_id}").json()["game_state"]

            assert play_turn_and_wait(client, run_id)["status"] == "done"
            assert f"Jonas: {SECRET} (wissen: Jonas)" in story.world_state
            assert "[knowledge]" not in story.world_state
            turn.does = "learns"
            learning = play_turn_and_wait(client, run_id)
            assert learning["status"] == "done", learning
            learned = _secrets(state())
            assert learned == (
                AT_START[0] | {SECRET: "player_known"},
                AT_START[1] | {("Mira", SECRET, 2, None)},
            )
            assert _secrets(state()) == learned  # loaded again from the database

            turn.does = "forgets"
            forgetting = play_turn_and_wait(client, run_id)
            assert forgetting["status"] == "done", forgetting
            forgotten = _secrets(state())
            assert forgotten == (
                AT_START[0],
                AT_START[1] | {("Mira", SECRET, 2, 3)},
            )
            assert _secrets(state()) == forgotten  # loaded again from the database

            turn.does = ""
            assert play_turn_and_wait(client, run_id)["status"] == "done"
            assert f"Jonas: {SECRET} (wissen: Jonas)\n" in story.world_state + "\n"

            turn.does = "learns"
            relearning = play_turn_and_wait(client, run_id)
            assert relearning["status"] == "done", relearning
            assert _secrets(state()) == (
                AT_START[0] | {SECRET: "player_known"},
                AT_START[1] | {("Mira", SECRET, 5, None)},
            )

            turn.does = ""
            undone = replay(client, run_id, relearning["input_id"])
            assert undone.status_code == 202, undone.text
            assert wait_for_input(client, run_id, relearning["input_id"])["status"] == "done"
            assert _secrets(state()) == forgotten

            again = replay(client, run_id, learning["input_id"])
            assert again.status_code == 202, again.text
            assert wait_for_input(client, run_id, learning["input_id"])["status"] == "done"
            assert _secrets(state()) == AT_START
    finally:
        for run_id in run_ids:
            _delete_run(connections, StableId(UUID(run_id)))


