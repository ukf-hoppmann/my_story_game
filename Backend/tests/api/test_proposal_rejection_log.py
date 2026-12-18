"""Ein häufiger Modellfehler im Fake-Zug: die Ablehnung steht textfrei im Log (TASK-077).

Das Modell lässt einen Gegenstand einen anderen besitzen („Nur Akteure können
Gegenstände besitzen“). Erwartet: genau eine ``proposal_rejected``-Zeile mit
Code, Bereich und Typen, ohne Prosa oder Namen.
"""

from __future__ import annotations

import json

import httpx

from story_game.api.background_turns import BackgroundTurnRunner
from story_game.application import ApproveStoryTurnChanges, Success
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.story_prompt_sections import extraction_projection
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.infrastructure.llm.lmstudio import (
    LmStudioStoryGenerationAdapter,
    LmStudioTurnExtractionAdapter,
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

PROSE_MARKER = "ZEBRAPROSA"
NAME_MARKER = "ZEBRAGEGENSTAND"


def _handle(entity_id) -> str:
    state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    selected = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state, (w.MAREN,), "Ich gehe hinaus.")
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
                "added_facts": [{"statement": f"{PROSE_MARKER} dunkel.", "evidence": "Maren geht"}],
                "removed_facts": [],
                "scene": [],
            }
        )
    )


def test_a_rejected_possession_is_logged_with_code_and_item_but_no_text() -> None:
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
        story_port=LmStudioStoryGenerationAdapter(client, capture.router),
        extraction_port=LmStudioTurnExtractionAdapter(client, capture.router),
        summary_port=FakeSummaryPort(),
        approve=ApproveStoryTurnChanges(lambda: sid(next(ids)), diagnostics),
    )
    runner = BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs))
    runner.submit(request()).result(timeout=5)
    runner.shutdown()
    http_client.close()

    (rejected,) = [e for e in capture.entries if e["event"] == "proposal_rejected"]
    assert rejected["code"] == "possesses_source_not_actor"
    assert (rejected["area"], rejected["index"]) == ("added_links", 0)
    assert rejected["link_kind"] == "possesses"
    assert (rejected["source_kind"], rejected["target_kind"]) == ("item", "item")
    assert (rejected["source_new"], rejected["target_new"]) == (False, True)
    assert rejected["lost_items"] == 2
    assert rejected["run_id"] == str(RUN_ID)
    assert rejected["input_id"] == str(INPUT_ID)
    assert PROSE_MARKER not in repr(capture.entries)
    assert NAME_MARKER not in repr(capture.entries)
