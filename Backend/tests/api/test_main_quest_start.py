"""From the wizard to the stored game: the main quest over API and Postgres.

Only the model server is replaced: the real adapter builds the request and reads
the answer of a recorded chat client.
"""

from __future__ import annotations

import json
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from story_game.domain import StableId
from story_game.infrastructure.llm.openai_compatible.main_quest_adapters import (
    OpenAiCompatibleMainQuestDerivationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.models import (
    ChatRequest,
    ChatResponse,
)
from story_game.infrastructure.llm.openai_compatible.story_initialization_adapter import (
    OpenAiCompatibleStoryInitializationAdapter,
)
from story_game.infrastructure.persistence.postgres import PostgresPlayerInputStore
from tests.api.test_api import build_dependencies, dev_identity_app
from tests.persistence.test_postgres_persistence import (
    _delete_run,
    postgres_store,  # noqa: F401 - reused fixture
)


class RecordedChatClient:
    def __init__(self) -> None:
        self.requests: list[ChatRequest] = []

    def complete(self, request: ChatRequest) -> ChatResponse:
        self.requests.append(request)
        if request.response_format.name == "main_quest_next":
            return ChatResponse(
                json.dumps(
                    {
                        "title": "Den verschwundenen Bruder finden",
                        "description": "Maren findet heraus, wo ihr Bruder ist.",
                        "stages": [],
                    }
                ),
                "stop",
            )
        answer: dict[str, object] = {
            "narration": "Maren steht vor dem leeren Haus ihres Bruders.",
            "continuation_options": ["Eintreten"],
        }
        return ChatResponse(json.dumps(answer), "stop")


def _start_and_load(postgres, quests_enabled: bool) -> tuple[dict, list[ChatRequest]]:
    store, connections = postgres
    store.inputs = PostgresPlayerInputStore(connections)
    chat = RecordedChatClient()
    dependencies = build_dependencies(
        store,
        story_init_port=OpenAiCompatibleStoryInitializationAdapter(
            chat, "fake-provider", "Test"
        ),
        main_quest_derivation_port=OpenAiCompatibleMainQuestDerivationAdapter(
            chat, "fake-provider", "Test"
        ),
    )
    run_id = None
    try:
        with TestClient(dev_identity_app(dependencies)) as client:
            proposal = client.post(
                "/api/v1/runs/proposals",
                json={
                    "initial_prompt": "Maren sucht ihren Bruder.",
                    "control_mode": "player",
                    "controllable_characters": [{"name": f"Maren {uuid4()}"}],
                    "quests_enabled": quests_enabled,
                },
            )
            assert proposal.status_code == 201, proposal.text
            (character,) = proposal.json()["world"]["entities"]
            confirmed = client.post(
                "/api/v1/runs",
                json={
                    "proposal_id": proposal.json()["proposal_id"],
                    "character_decisions": [
                        {"entity_id": character["id"], "role": "player"}
                    ],
                },
            )
            assert confirmed.status_code == 201, confirmed.text
            run_id = confirmed.json()["game_run"]["id"]
            loaded = client.get(f"/api/v1/runs/{run_id}").json()
    finally:
        if run_id is not None:
            _delete_run(connections, StableId(UUID(run_id)))
    return loaded["game_state"], chat.requests


def test_the_confirmed_quest_is_stored_with_its_owner(postgres_store) -> None:
    state, requests = _start_and_load(postgres_store, True)

    (player,) = state["world"]["entities"]
    (goal,) = state["world"]["goals"]
    assert goal["title"] == "Den verschwundenen Bruder finden"
    assert (goal["kind"], goal["status"]) == ("main", "open")
    assert goal["owner_entity_ids"] == [player["id"]]
    assert state["configuration"]["quests_enabled"] is True
    assert [item.response_format.name for item in requests] == [
        "story_initialization",
        "main_quest_next",
    ]


def test_disabled_quests_give_no_goal_and_no_quest_prompt(postgres_store) -> None:
    state, requests = _start_and_load(postgres_store, False)
    (request,) = requests

    assert state["world"]["goals"] == []
    assert state["configuration"]["quests_enabled"] is False
    assert "main_quest" not in request.messages[0].content
    assert "main_quest" not in request.response_format.schema["properties"]
