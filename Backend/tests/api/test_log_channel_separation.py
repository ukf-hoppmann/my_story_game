"""Wächtertest (TASK-075): Story-Text erreicht nur die Inhaltsdatei.

Zug und Spielstart laufen mit Fake-Modell im Profil ``debug`` (Dateien in
``tmp_path``). Marker in Prosa, Spielereingabe und Figurennamen dürfen weder in
der Betriebs- noch in der Analysedatei stehen; jede ``content_id`` der
Analysedatei steht in der Inhaltsdatei. Im Profil ``prod`` entstehen keine
Debug-Dateien.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

from story_game.api.background_turns import BackgroundTurnRunner
from story_game.application import (
    ApproveStoryTurnChanges,
    ExtractInitialWorldState,
    InitializeStory,
    ProposeGameRun,
    Success,
)
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationOptions,
    InitialExtractionPromptSelectionResolver,
    ModelSelection,
    StoryInitializationPromptResolver,
)
from story_game.application.propose_game_run import ProposeGameRunRequest
from story_game.application.run_initiator import RunInitiator
from story_game.application.seed_world_state import BuildSeedWorldState
from story_game.application.story_initialization import GenerateInitialStoryState
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.llm.lmstudio import (
    LmStudioInitialWorldExtractionAdapter,
    LmStudioStoryGenerationAdapter,
    LmStudioStoryInitializationAdapter,
    LmStudioTurnExtractionAdapter,
)
from story_game.infrastructure.llm.openai_compatible.client import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from story_game.infrastructure.persistence.in_memory_proposal_store import InMemoryProposalStore
from story_game.utils.logging import log_context
from story_game.utils.logging.profiles import build_log_router
from story_game.utils.logging.router import LogRouter
from story_game.utils.logging.settings import LoggingMode, LoggingSettings
from tests.api.test_api import PROMPT_ROOT
from tests.api.test_turn_log_correlation import SECRET_REF
from tests.application.test_play_story_turn import (
    FakeSummaryPort,
    request,
    workflow,
)
from tests.application.test_propose_game_run import configuration
from tests.application.world_tracking_double import FixedWorldTrackingPolicy
from tests.ids import sid

MARKER_PROSE = "ZEBRAPROSA"
MARKER_INPUT = "ZEBRAEINGABE"
MARKER_NAME = "ZEBRAFIGUR"


def _settings(tmp_path: Path, mode: LoggingMode) -> LoggingSettings:
    return LoggingSettings(
        mode=mode,
        file_path=str(tmp_path / "story-game.log"),
        analysis_file_path=str(tmp_path / "story-game.debug.jsonl"),
        content_file_path=str(tmp_path / "story-game.content.jsonl"),
    )


def _reply(document: dict) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [
                {"message": {"content": json.dumps(document)}, "finish_reason": "stop"}
            ]
        },
    )


def _fake_model(incoming: httpx.Request) -> httpx.Response:
    name = json.loads(incoming.content)["response_format"]["json_schema"]["name"]
    if name == "story_generation":
        return _reply(
            {"narration": f"{MARKER_PROSE} Maren geht.", "continuation_options": ["Weiter"]}
        )
    if name == "story_initialization":
        return _reply(
            {
                "narration": f"{MARKER_PROSE} {MARKER_NAME} betritt den Raum.",
                "continuation_options": [f"{MARKER_PROSE} weiter"],
            }
        )
    if name == "world_initialization":
        return _reply(
            {
                "entities": [
                    {
                        "local_ref": "figur",
                        "kind": "character",
                        "label": MARKER_NAME,
                        "description": MARKER_PROSE,
                        "conditions": [],
                        "aliases": [],
                    },
                    {
                        "local_ref": "ort",
                        "kind": "location",
                        "label": "Raum",
                        "description": "",
                        "conditions": [],
                        "aliases": [],
                    },
                ],
                "links": [],
                "facts": [],
                "scene_refs": ["ort"],
                "suggested_title": MARKER_PROSE,
            }
        )
    return _reply(
        {
            "new_entities": [],
            "entity_updates": [],
            "added_links": [],
            "removed_links": [],
            "added_facts": [
                {"statement": f"{MARKER_PROSE} dunkel.", "subject_ref": SECRET_REF}
            ],
            "removed_facts": [],
            "scene": [],
        }
    )


class _Config:
    def resolve(self, task):
        return Success(
            GenerationConfiguration(ModelSelection("lmstudio", "m"), GenerationOptions())
        )


def _client(router: LogRouter, http_client: httpx.Client) -> OpenAiCompatibleClient:
    return OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"),
        http_client=http_client,
        router=router,
    )


def _play_turn(router: LogRouter) -> None:
    diagnostics = RouterDiagnosticsLog(router)
    http_client = httpx.Client(
        transport=httpx.MockTransport(_fake_model), base_url="http://provider.test/v1/"
    )
    client = _client(router, http_client)
    ids = iter(f"approve-{n}" for n in range(1, 50))
    play, store = workflow(
        story_port=LmStudioStoryGenerationAdapter(client, router),
        extraction_port=LmStudioTurnExtractionAdapter(client, router),
        summary_port=FakeSummaryPort(),
        approve=ApproveStoryTurnChanges(lambda: sid(next(ids)), diagnostics),
        player_input=MARKER_INPUT,
    )
    play._diagnostics = diagnostics  # the workflow's own trace/content calls
    runner = BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs, diagnostics))
    runner.submit(request()).result(timeout=5)
    runner.shutdown()
    http_client.close()


def _start_game(router: LogRouter) -> None:
    diagnostics = RouterDiagnosticsLog(router)
    http_client = httpx.Client(
        transport=httpx.MockTransport(_fake_model), base_url="http://provider.test/v1/"
    )
    client = _client(router, http_client)
    catalog = FilePromptPackageCatalog(PROMPT_ROOT)
    initializer = InitializeStory(
        GenerateInitialStoryState(
            StoryInitializationPromptResolver(catalog),
            _Config(),
            LmStudioStoryInitializationAdapter(client, router),
            lambda: datetime.now(UTC),
            diagnostics,
        ),
        ExtractInitialWorldState(
            InitialExtractionPromptSelectionResolver(catalog),
            _Config(),
            LmStudioInitialWorldExtractionAdapter(client, router),
            diagnostics=diagnostics,
        ),
        diagnostics,
        seed_world=BuildSeedWorldState(),
        world_tracking=FixedWorldTrackingPolicy(True),
    )
    propose = ProposeGameRun(
        initializer, InMemoryProposalStore(), diagnostics=diagnostics
    )
    with log_context.bind(request_id="req-1"):
        result = propose.apply(
            ProposeGameRunRequest(
                configuration=configuration("player"),
                initial_prompt=f"{MARKER_INPUT} beginnt.",
                initiator=RunInitiator("https://identity.example/story", "user-1"),
                controllable_characters=(ControllableCharacterSeed(MARKER_NAME),),
            )
        )
    http_client.close()
    assert isinstance(result, Success), result


def _lines(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _assert_separated(tmp_path: Path, markers: tuple[str, ...]) -> None:
    operational = (tmp_path / "story-game.log").read_text(encoding="utf-8")
    analysis_path = tmp_path / "story-game.debug.jsonl"
    content_path = tmp_path / "story-game.content.jsonl"
    analysis = analysis_path.read_text(encoding="utf-8")
    content = content_path.read_text(encoding="utf-8")
    for marker in markers:
        assert marker not in operational, marker
        assert marker not in analysis, marker
    assert any(marker in content for marker in markers)

    stored = {entry["content_id"] for entry in _lines(content_path)}
    referenced = {
        entry["content"] for entry in _lines(analysis_path) if "content" in entry
    }
    assert referenced, "die Analysedatei verweist auf keinen Inhalt"
    assert referenced <= stored


def test_a_turn_keeps_story_text_out_of_operational_and_analysis_files(
    tmp_path: Path,
) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)

    _play_turn(router)

    _assert_separated(
        tmp_path, (MARKER_PROSE, MARKER_INPUT, "Maren", SECRET_REF)
    )


def test_a_game_start_keeps_story_text_out_of_operational_and_analysis_files(
    tmp_path: Path,
) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)

    _start_game(router)

    _assert_separated(tmp_path, (MARKER_PROSE, MARKER_INPUT, MARKER_NAME))
    assert all(
        entry.get("request_id") == "req-1"
        for entry in _lines(tmp_path / "story-game.debug.jsonl")
    )


def test_prod_writes_neither_analysis_nor_content_file(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.PROD), install_bridge=False)

    _play_turn(router)
    _start_game(router)

    assert (tmp_path / "story-game.log").exists()
    assert not (tmp_path / "story-game.debug.jsonl").exists()
    assert not (tmp_path / "story-game.content.jsonl").exists()
    log = (tmp_path / "story-game.log").read_text(encoding="utf-8")
    for marker in (MARKER_PROSE, MARKER_INPUT, MARKER_NAME, "Maren", SECRET_REF):
        assert marker not in log
