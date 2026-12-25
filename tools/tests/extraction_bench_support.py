"""Doppel und Beispieldaten für die Tests von ``tools.extraction_bench``.

Kein echtes Modell, keine echte Datenbank: ``FakeWorld`` ersetzt den
Snapshot-Leser, ``FakeClient`` den OpenAI-kompatiblen Client.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from story_game.application.contracts import Success
from story_game.application.llm import (
    GenerationConfiguration,
    GenerationConfigurationResolver,
    GenerationOptions,
    GenerationTask,
    ModelSelection,
)
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    EntityLink,
    Fact,
    GameConfiguration,
    GameState,
    PromptProfile,
    RelationKind,
    StableId,
    StateRevision,
    StoryState,
    WorldEntity,
    WorldState,
)
from story_game.infrastructure.llm import FilePromptPackageCatalog
from story_game.infrastructure.llm.openai_compatible import (
    ChatRequest,
    ChatResponse,
    TransportError,
)

from tools.extraction_bench.model import ModelRunner, ResponseRecorder
from tools.extraction_bench.turns import StoredTurn
from tools.extraction_bench.variants import Services
from tools.extraction_bench.world import CommittedTurn, StoredInput

PROMPTS = Path(__file__).resolve().parents[2] / "Backend" / "prompts"
NARRATION = "Maren nimmt das Brot vom Tisch und grüßt den Wirt im Wirtshaus."
PLAYER_INPUT = "Ich nehme das Brot und denke an den Schwarzwald."
QUOTE = "Maren nimmt das Brot vom Tisch"
RUN = "11111111-1111-1111-1111-111111111111"
INPUT = "22222222-2222-2222-2222-222222222222"
CONTENT = "c0ffee00c0ffee00c0ffee00c0ffee00"
MOMENT = datetime(2026, 12, 18, 10, 0, tzinfo=UTC)


def sid(value: str) -> StableId:
    return StableId(uuid5(NAMESPACE_URL, f"extraction-bench-test:{value}"))


MAREN, WIRT, TAVERN, FOREST, SWORD = (sid(n) for n in ("maren", "wirt", "tavern", "forest", "sword"))


def world() -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(MAREN, EntityKind.CHARACTER, "Maren", actor=ActorProfile(ActorRole.PLAYER)),
            WorldEntity(
                WIRT, EntityKind.CHARACTER, "Bertram", aliases=("der Wirt",),
                actor=ActorProfile(ActorRole.NEUTRAL),
            ),
            WorldEntity(TAVERN, EntityKind.LOCATION, "Wirtshaus"),
            WorldEntity(FOREST, EntityKind.LOCATION, "Schwarzwald"),
            WorldEntity(SWORD, EntityKind.ITEM, "Silberschwert"),
        ),
        links=(
            EntityLink(sid("l-maren"), MAREN, TAVERN, RelationKind.LOCATED_IN),
            EntityLink(sid("l-wirt"), WIRT, TAVERN, RelationKind.LOCATED_IN),
            EntityLink(sid("l-sword"), MAREN, SWORD, RelationKind.POSSESSES),
        ),
        facts=(Fact(sid("f-fire"), "Im Wirtshaus brennt ein Feuer.", subject_id=TAVERN),),
        scene_location_ids=(TAVERN,),
    )


def configuration() -> GameConfiguration:
    return GameConfiguration(
        language="de",
        prompt_profile=PromptProfile(
            genre="dark_fantasy", tone="balanced", prose_style="balanced",
            perspective="second_person", pacing="balanced", control_mode="player",
            player_agency="strict", consequence="balanced", challenge="balanced",
            content_profile="teen",
        ),
        narrative_boundaries=(),
        prompt_package_id="story.base",
        prompt_package_version="1",
    )


def state(revision: int, world_state: WorldState | None = None) -> GameState:
    return GameState(
        sid("run"), StateRevision(revision), configuration(), world_state or world(), StoryState()
    )


def projection():
    selected = build_extraction_excerpt_selection().apply(
        SelectExtractionExcerptRequest(world(), (MAREN,), NARRATION)
    )
    assert isinstance(selected, Success)
    return extraction_projection(selected.data)


def handle(label: str) -> str:
    shapes = projection().entity_shapes
    return next(h for h, shape in shapes.items() if shape.names[0] == label)


def link_handle(source: StableId, target: StableId) -> str:
    current = projection()
    link = next(
        item for item in world().links if item.source_id == source and item.target_id == target
    )
    return next(h for h, value in current.link_handles.items() if value == link.id)


def stored_turn(base_revision: int | None = 1, content_id: str = CONTENT, input_id: str = INPUT) -> StoredTurn:
    return StoredTurn(
        RUN, input_id, content_id, MOMENT, NARRATION, projection().text, base_revision
    )


class FakeWorld:
    """Snapshot-Leser-Doppel: Revision → Zustand."""

    def __init__(
        self,
        states: dict[int, GameState] | None = None,
        committed: CommittedTurn | None = None,
        revision_before: int | None = 1,
    ) -> None:
        self.states = states or {1: state(1)}
        self.committed = committed
        self._revision_before = revision_before
        self.loaded: list[int] = []

    def load_state(self, run_id: str, revision: int) -> GameState:
        self.loaded.append(revision)
        return self.states[revision]

    def load_input(self, run_id: str, input_id: str) -> StoredInput:
        return StoredInput(PLAYER_INPUT, "issuer", "subject")

    def controlled_ids(self, run_id: str, issuer: str, subject: str):
        return (MAREN,)

    def revision_before(self, run_id: str, moment: datetime) -> int | None:
        return self._revision_before

    def committed_turn(self, run_id: str, input_id: str) -> CommittedTurn | None:
        return self.committed

    def prompt_catalog(self):
        return FilePromptPackageCatalog(PROMPTS)


class FixedResolver(GenerationConfigurationResolver):
    def __init__(self, max_tokens: int | None = 8192) -> None:
        self._max = max_tokens

    def resolve(self, task: GenerationTask):
        return Success(
            GenerationConfiguration(
                ModelSelection("lmstudio", "fake-model"), GenerationOptions(0.3, self._max)
            )
        )


def answer(**areas: Any) -> str:
    """Antwort des Modells im Schema ``turn_changes`` (mit Belegen)."""

    body: dict[str, Any] = {
        "new_entities": [], "entity_updates": [], "added_links": [],
        "removed_links": [], "added_facts": [], "removed_facts": [], "deactivated_entities": [], "scene": [],
    }
    body.update(areas)
    return json.dumps(body, ensure_ascii=False)


def brot_answer() -> str:
    return answer(
        new_entities=[{
            "local_ref": "ne1", "kind": "item", "label": "Brotlaib", "same_as": None, "item_type": None, "description": "",
            "conditions": [], "aliases": [], "evidence": QUOTE,
        }],
        added_links=[{
            "source_ref": handle("Maren"), "target_ref": "ne1", "kind": "possesses",
            "quantity": None, "description": "", "evidence": QUOTE,
        }],
    )


class FakeClient:
    """Client-Doppel: liefert Antworten der Reihe nach; kennt Token und Denken."""

    def __init__(self, recorder: ResponseRecorder, replies: list[Any]) -> None:
        self._recorder = recorder
        self._replies = list(replies)
        self.requests: list[ChatRequest] = []

    def complete(self, request: ChatRequest) -> ChatResponse:
        self.requests.append(request)
        reply = self._replies.pop(0) if len(self._replies) > 1 else self._replies[0]
        text, finish = reply if isinstance(reply, tuple) else (reply, "stop")
        self._recorder.status = 200
        self._recorder.document = {
            "choices": [{
                "finish_reason": finish,
                "message": {
                    "content": text,
                    "reasoning_content": f"Ich prüfe {handle('Maren')} und {handle('Maren')} noch einmal.",
                },
            }],
            "usage": {
                "prompt_tokens": 1800, "completion_tokens": 900, "total_tokens": 2700,
                "completion_tokens_details": {"reasoning_tokens": 700},
            },
        }
        if finish == "length":
            from story_game.infrastructure.llm.openai_compatible import TransportErrorKind

            raise TransportError(TransportErrorKind.INCOMPLETE, "am Limit abgeschnitten")
        return ChatResponse(text, finish, "call1")


def services(replies: list[Any], max_tokens: int | None = 8192) -> tuple[Services, FakeClient]:
    recorder = ResponseRecorder()
    client = FakeClient(recorder, replies)
    runner = ModelRunner({"lmstudio": client}, recorder)  # type: ignore[dict-item]
    return Services(FilePromptPackageCatalog(PROMPTS), FixedResolver(max_tokens), runner), client


def write_jsonl(path: Path, entries: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n", encoding="utf-8")
    return path


def request_entry(
    content_id: str = CONTENT, input_id: str = INPUT, moment: str = "2026-12-18T10:00:00+00:00"
) -> dict[str, Any]:
    return {
        "event": "extract_story_turn_changes.request", "level": "DEBUG", "timestamp": moment,
        "run_id": RUN, "input_id": input_id, "content_id": content_id,
        "narration": NARRATION, "world_state": projection().text,
    }
