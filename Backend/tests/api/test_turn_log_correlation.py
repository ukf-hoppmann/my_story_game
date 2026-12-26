"""Ein Zug mit Fake-Modell: alle Logzeilen sind zuordenbar, keine Ref-Werte im Log (TASK-074)."""

from __future__ import annotations

import json

import httpx

from story_game.api.background_turns import BackgroundTurnRunner
from story_game.application.execute_story_turn import ExecuteStoryTurn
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

SECRET_REF = "GeheimerOrtsname"


def _reply(content: str) -> httpx.Response:
    return httpx.Response(
        200, json={"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    )


def _fake_model(incoming: httpx.Request, *, evidence: bool = True) -> httpx.Response:
    payload = json.loads(incoming.content)
    if payload["response_format"]["json_schema"]["name"] == "story_generation":
        return _reply(json.dumps({"narration": "Maren geht hinaus.", "continuation_options": ["Weiter"]}))
    return _reply(
        json.dumps(
            {
                "new_entities": [],
                "entity_updates": [],
                "added_links": [],
                "removed_links": [],
                "added_facts": [
                    {"statement": "Der Ort ist dunkel.", "subject_ref": SECRET_REF, "lifetime": "dauerhaft"}
                    | ({"evidence": "dunkel"} if evidence else {})
                ],
                "removed_facts": [],
                "deactivated_entities": [],
                "scene": [],
            }
        )
    )


def _play_turn(*, evidence: bool = True) -> list[dict]:
    capture = CapturedLogs()
    http_client = httpx.Client(
        transport=httpx.MockTransport(lambda r: _fake_model(r, evidence=evidence)), base_url="http://provider.test/v1/"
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

    return capture.entries


def test_every_line_of_a_turn_carries_its_ids_and_no_ref_value() -> None:
    entries = _play_turn()
    calls = [e for e in entries if e["event"] == "llm.call"]
    dropped = [e for e in entries if e["event"] == "proposal_item_dropped"]
    assert len(calls) == 2 and len(dropped) == 1
    for entry in calls + dropped:
        assert entry["run_id"] == str(RUN_ID)
        assert entry["input_id"] == str(INPUT_ID)
    assert all(e["call_id"] for e in calls)
    assert len({e["call_id"] for e in calls}) == 2
    assert (dropped[0]["area"], dropped[0]["ref_shape"]) == ("added_facts", "name_like")
    assert SECRET_REF not in repr(entries)


def test_an_invalid_answer_is_traceable_to_its_call_and_turn() -> None:
    entries = _play_turn(evidence=False)

    (invalid,) = [e for e in entries if e["event"] == "llm.response_invalid"]
    call_ids = [e["call_id"] for e in entries if e["event"] == "llm.call"]
    assert invalid["call_id"] in call_ids
    assert invalid["run_id"] == str(RUN_ID)
    assert invalid["input_id"] == str(INPUT_ID)
    assert SECRET_REF not in repr(entries)
