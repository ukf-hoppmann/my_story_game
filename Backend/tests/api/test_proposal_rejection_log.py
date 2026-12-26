"""Ein häufiger Modellfehler im Fake-Zug: der verworfene Eintrag steht textfrei im Log (TASK-077, TASK-091).

Das Modell lässt einen Gegenstand einen anderen besitzen („Nur Akteure können
Gegenstände besitzen“). Erwartet: genau eine ``proposal_item_dropped``-Zeile mit
Code, Bereich und Typen, ohne Prosa oder Namen; der Rest des Zugs wird übernommen.
"""

from __future__ import annotations

import json

import httpx

from story_game.api.background_turns import BackgroundTurnRunner
from story_game.application import (
    Success,
)
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.infrastructure.llm.openai_compatible.story_generation_adapter import (
    OpenAiCompatibleStoryGenerationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.turn_extraction_adapter import (
    OpenAiCompatibleTurnExtractionAdapter,
)
from story_game.infrastructure.llm.openai_compatible.client import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import (
    INPUT_ID,
    RUN_ID,
    FakeSummaryPort,
    request,
    workflow,
)
from tests.ids import sid
from tests.infrastructure.log_capture import CapturedLogs
from story_game.application.world_approval.approve_story_turn_changes import build_approve_story_turn_changes

PROSE_MARKER = "ZEBRAPROSA"
NAME_MARKER = "ZEBRAGEGENSTAND"


def _handle(entity_id) -> str:
    state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    selected = build_extraction_excerpt_selection().apply(
        SelectExtractionExcerptRequest(state.world, (w.MAREN,), "Maren geht.")
    )
    assert isinstance(selected, Success)
    handles = extraction_projection(selected.data).entity_handles
    return next(handle for handle, value in handles.items() if value == entity_id)


def _reply(content: str) -> httpx.Response:
    return httpx.Response(
        200, json={"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    )


def _fake_model(incoming: httpx.Request) -> httpx.Response:
    name = json.loads(incoming.content)["response_format"]["json_schema"]["name"]
    if name == "story_generation":
        return _reply(
            json.dumps(
                {"narration": f"{PROSE_MARKER} Maren geht.", "continuation_options": ["Weiter"]}
            )
        )
    return _reply(
        json.dumps(
            {
                "new_entities": [
                    {
                        "local_ref": "ne1",
                        "kind": "item",
                        "label": NAME_MARKER,
                        "same_as": None, "item_type": None,
                        "description": "",
                        "conditions": [],
                        "aliases": [],
                        "evidence": "Maren geht",
                    }
                ],
                "entity_updates": [],
                "added_links": [
                    {
                        "source_ref": _handle(w.SWORD),
                        "target_ref": "ne1",
                        "kind": "possesses",
                        "evidence": "Maren geht",
                    }
                ],
                "removed_links": [],
                "added_facts": [{"statement": f"{PROSE_MARKER} dunkel.", "lifetime": "dauerhaft",
                                "evidence": "Maren geht"}],
                "removed_facts": [],
                "deactivated_entities": [],
                "scene": [],
            }
        )
    )


def test_a_dropped_possession_is_logged_with_code_and_item_but_no_text() -> None:
    capture = CapturedLogs()
    http_client = httpx.Client(
        transport=httpx.MockTransport(_fake_model), base_url="http://provider.test/v1/"
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"),
        http_client=http_client,
        router=capture.router,
    )
    diagnostics = RouterDiagnosticsLog(capture.router)
    ids = iter(f"approve-{n}" for n in range(1, 50))
    play, store = workflow(
        story_port=OpenAiCompatibleStoryGenerationAdapter(client, "lmstudio", "LM Studio", capture.router),
        extraction_port=OpenAiCompatibleTurnExtractionAdapter(client, "lmstudio", "LM Studio", capture.router),
        summary_port=FakeSummaryPort(),
        approve=build_approve_story_turn_changes(lambda: sid(next(ids)), diagnostics),
    )
    runner = BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs))
    runner.submit(request()).result(timeout=5)
    runner.shutdown()
    http_client.close()

    (dropped,) = [e for e in capture.entries if e["event"] == "proposal_item_dropped"]
    assert dropped["code"] == "possesses_source_not_actor"
    assert dropped["cause"] == "invariant"
    assert (dropped["area"], dropped["index"]) == ("added_links", 0)
    assert dropped["link_kind"] == "possesses"
    assert (dropped["source_kind"], dropped["target_kind"]) == ("item", "item")
    assert (dropped["source_new"], dropped["target_new"]) == (False, True)
    assert dropped["content_id"]
    assert dropped["run_id"] == str(RUN_ID)
    assert dropped["input_id"] == str(INPUT_ID)
    (summary,) = [e for e in capture.entries if e["event"] == "proposal_partially_approved"]
    assert (summary["approved"], summary["dropped"]) == (2, 1)
    assert not [e for e in capture.entries if e["event"] == "proposal_rejected"]
    assert PROSE_MARKER not in repr(capture.entries)
    assert NAME_MARKER not in repr(capture.entries)
