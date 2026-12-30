"""Wächtertest (TASK-075): Story-Text erreicht nur die Inhaltsdatei.

Zug und Spielstart laufen mit Fake-Modell im Profil ``debug`` (Dateien in
``tmp_path``). Marker in Prosa, Spielereingabe und Figurennamen dürfen weder in
der Betriebs- noch in der Analysedatei stehen; jede ``content_id`` der
Analysedatei steht in der Inhaltsdatei. Im Profil ``prod`` entstehen keine
Debug-Dateien.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import httpx

from story_game.api.background_turns import BackgroundTurnRunner
from story_game.application import (
    ProposeGameRun,
    Success,
)
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.initialization_models import ControllableCharacterSeed
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationOptions,
    ExtractionPromptSelectionResolver,
    ModelSelection,
    StoryInitializationPromptResolver,
)
from story_game.application.propose_game_run import ProposeGameRunRequest
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_initialization import GenerateInitialStoryState
from story_game.application.extract_story_turn_changes import (
    build_extract_story_turn_changes,
)
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    EntityLink,
    RelationKind,
    WorldEntity,
)
from story_game.infrastructure.diagnostics import RouterDiagnosticsLog
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.llm.openai_compatible.story_generation_adapter import (
    OpenAiCompatibleStoryGenerationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.story_initialization_adapter import (
    OpenAiCompatibleStoryInitializationAdapter,
)
from story_game.infrastructure.llm.openai_compatible.turn_extraction_adapter import (
    OpenAiCompatibleTurnExtractionAdapter,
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
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import (
    FakeStore,
    FakeSummaryPort,
    request,
    run_with,
    workflow,
)
from tests.application.test_propose_game_run import configuration
from tests.ids import sid
from story_game.application.initialize_story import build_initialize_story
from story_game.application.llm import MainQuestPromptResolver
from story_game.application.main_quest.derive_main_quest import DeriveMainQuest
from story_game.application.main_quest.draft_main_quest import DraftMainQuest
from story_game.infrastructure.llm.openai_compatible.main_quest_adapters import (
    OpenAiCompatibleMainQuestDerivationAdapter,
)
from story_game.application.world_approval.approve_initial_world import build_approve_initial_world
from story_game.application.world_approval.approve_story_turn_changes import build_approve_story_turn_changes

MARKER_PROSE = "ZEBRAPROSA"
MARKER_INPUT = "ZEBRAEINGABE"
MARKER_NAME = "ZEBRAFIGUR"
MARKER_ALIAS = "ZEBRAALIAS"
MARKER_EVIDENCE = "ZEBRABELEG"
LOTTA = sid("lotta")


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


def _new_entity(ref: str, kind: str, label: str, description: str) -> dict[str, object]:
    return {
        "local_ref": ref,
        "kind": kind,
        "label": label,
        "same_as": None,
        "item_type": None,
        "description": description,
        "conditions": [],
        "aliases": [],
        "evidence": MARKER_PROSE,
    }


def _is_opening(incoming: httpx.Request) -> bool:
    messages = json.loads(incoming.content)["messages"]
    return "Dies ist die Eröffnung eines neuen Spiels" in messages[0]["content"]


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
    if name == "main_quest_next":
        return _reply(
            {
                "title": f"{MARKER_PROSE} Quest",
                "description": f"{MARKER_PROSE} Ziel.",
                "stages": [{"text": f"{MARKER_PROSE} Etappe", "target": 1}],
            }
        )
    if _is_opening(incoming):
        return _reply(
            {
                "new_entities": [
                    _new_entity("figur", "character", MARKER_NAME, MARKER_PROSE),
                    _new_entity("ort", "location", "Raum", ""),
                ],
                "entity_updates": [],
                "added_links": [],
                "removed_links": [],
                "added_facts": [],
                "removed_facts": [],
                "deactivated_entities": [],
                "scene": [{"reference": "ort", "evidence": MARKER_PROSE}],
            }
        )
    return _reply(
        {
            "new_entities": [],
            "entity_updates": [],
            "added_links": [],
            "removed_links": [],
            "added_facts": [
                {
                    "statement": f"{MARKER_PROSE} dunkel.",
                    "subject_ref": SECRET_REF,
                    "lifetime": "dauerhaft",
                }
            ],
            "removed_facts": [],
            "deactivated_entities": [],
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


def _lotta_model(incoming: httpx.Request) -> httpx.Response:
    """A turn whose extraction names the known figure "Lotta" in lower case."""

    name = json.loads(incoming.content)["response_format"]["json_schema"]["name"]
    if name == "story_generation":
        return _reply(
            {"narration": f"{MARKER_PROSE} Lotta lacht.", "continuation_options": ["Weiter"]}
        )
    return _reply(
        {
            "new_entities": [
                {
                    "local_ref": "ne1",
                    "kind": "character",
                    "label": MARKER_NAME,
                    "same_as": None, "item_type": None,
                    "description": "",
                    "conditions": [],
                    "aliases": [MARKER_ALIAS],
                    "evidence": MARKER_EVIDENCE,
                },
                {
                    "local_ref": "ne2",
                    "kind": "character",
                    "label": "lotta",
                    "same_as": None, "item_type": None,
                    "description": "",
                    "conditions": [],
                    "aliases": [],
                    "evidence": MARKER_EVIDENCE,
                },
            ],
            "entity_updates": [],
            "added_links": [],
            "removed_links": [],
            "added_facts": [
                {
                    "statement": f"{MARKER_PROSE} lacht.",
                    "subject_ref": "lotta",
                    "lifetime": "dauerhaft",
                    "evidence": f"{MARKER_EVIDENCE} lacht",
                }
            ],
            "removed_facts": [],
            "deactivated_entities": [],
            "scene": [],
        }
    )


def _state_with_lotta() -> FakeStore:
    state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    lotta = WorldEntity(
        LOTTA,
        EntityKind.CHARACTER,
        "Lotta",
        aliases=(MARKER_ALIAS + "LOTTA",),
        actor=ActorProfile(ActorRole.NEUTRAL),
    )
    world = replace(
        state.world,
        entities=(*state.world.entities, lotta),
        links=(
            *state.world.links,
            EntityLink(sid("l-lotta-tavern"), LOTTA, w.TAVERN, RelationKind.LOCATED_IN),
        ),
    )
    return FakeStore(replace(state, world=world), run_with())


def _play_turn(router: LogRouter, *, model=_fake_model, store: FakeStore | None = None) -> None:
    diagnostics = RouterDiagnosticsLog(router)
    http_client = httpx.Client(
        transport=httpx.MockTransport(model), base_url="http://provider.test/v1/"
    )
    client = _client(router, http_client)
    ids = iter(f"approve-{n}" for n in range(1, 50))
    play, store = workflow(
        story_port=OpenAiCompatibleStoryGenerationAdapter(client, "lmstudio", "LM Studio", router),
        extraction_port=OpenAiCompatibleTurnExtractionAdapter(client, "lmstudio", "LM Studio", router),
        summary_port=FakeSummaryPort(),
        approve=build_approve_story_turn_changes(lambda: sid(next(ids)), diagnostics),
        player_input=MARKER_INPUT,
        store=store,
    )
    play._diagnostics = diagnostics  # the workflow's own trace/content calls
    for step in (play._generate_story, play._extract_changes, play._summarize_story):
        step._diagnostics = diagnostics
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
    initializer = build_initialize_story(
        GenerateInitialStoryState(
            StoryInitializationPromptResolver(catalog),
            _Config(),
            OpenAiCompatibleStoryInitializationAdapter(client, "lmstudio", "LM Studio", router),
            lambda: datetime.now(UTC),
            diagnostics,
        ),
        build_extract_story_turn_changes(
            ExtractionPromptSelectionResolver(catalog),
            _Config(),
            OpenAiCompatibleTurnExtractionAdapter(client, "lmstudio", "LM Studio", router),
            diagnostics,
        ),
        DraftMainQuest(
            DeriveMainQuest(
                MainQuestPromptResolver(catalog),
                _Config(),
                OpenAiCompatibleMainQuestDerivationAdapter(
                    client, "lmstudio", "LM Studio", router
                ),
                diagnostics,
            )
        ),
        diagnostics,
        turn_schedule=FixedTurnSchedulePolicy(),
        approve_world=build_approve_initial_world(diagnostics=diagnostics),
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


def test_the_run_name_reaches_only_the_content_file(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)
    run_name = "ZEBRASPIELNAME"
    state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
    base = run_with()

    _play_turn(router, store=FakeStore(state, replace(base, name=run_name)))

    operational = (tmp_path / "story-game.log").read_text(encoding="utf-8")
    analysis = (tmp_path / "story-game.debug.jsonl").read_text(encoding="utf-8")
    assert run_name not in operational
    assert run_name not in analysis
    named = [
        e
        for e in _lines(tmp_path / "story-game.content.jsonl")
        if e["event"] == "game_run.name"
    ]
    assert [(e["run_id"], e["name"]) for e in named] == [(str(sid("run")), run_name)]
    started = [
        e for e in _lines(tmp_path / "story-game.debug.jsonl")
        if e["event"] == "play_story_turn.start"
    ]
    assert started and all(isinstance(e["turn_number"], int) for e in started)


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


def test_a_name_like_ref_is_described_by_shape_and_hit_handle_only(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)

    _play_turn(router, model=_lotta_model, store=_state_with_lotta())

    analysis_path = tmp_path / "story-game.debug.jsonl"
    analysis = analysis_path.read_text(encoding="utf-8")
    operational = (tmp_path / "story-game.log").read_text(encoding="utf-8")
    for text in (analysis, operational):
        for marker in (
            MARKER_PROSE,
            MARKER_INPUT,
            MARKER_NAME,
            MARKER_ALIAS,
            MARKER_EVIDENCE,
            "lotta",
            "Lotta",
        ):
            assert marker not in text, marker
    entries = _lines(analysis_path)
    items = {
        (e["area"], e["index"]): e for e in entries if e["event"] == "proposal_item"
    }
    fact = items[("added_facts", 0)]
    assert fact["subject_ref_shape"] == "name_like"
    assert fact["subject_resolved"] is False
    assert str(fact["subject_name_match"]).startswith("e")
    assert fact["subject_matched_outside_context"] is False
    duplicate = items[("new_entities", 1)]
    assert str(duplicate["same_name_as"]).startswith("e")
    assert items[("new_entities", 0)]["alias_count"] == 1
    checks = [e for e in entries if e["event"] == "evidence_check"]
    assert checks and all(e["in_narration"] is False for e in checks if e["has_evidence"])
    assert any(e["event"] == "llm.request_shape" for e in entries)
    assert any(e["event"] == "prompt_origin" for e in entries)
    assert any(e["event"] == "turn_projection" for e in entries)
