"""Tidying through the real application: its own wiring, PostgreSQL and a local
stand-in for the model server (TASK-096).
"""

from __future__ import annotations

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from story_game.api.app import create_app
from story_game.api.config import ApiSettings
from story_game.infrastructure.persistence.postgres import PostgresConnectionFactory
from tests.api.sessions import sign_in

POSTGRES_DSN = os.environ.get("STORY_GAME_POSTGRES_DSN")
BACKEND = Path(__file__).parents[2]

DEBT = "BODOSCHULD ist noch offen."
SECRET = "SPIONGEHEIMNIS: Der Wirt dient der Krone."
APPLE = "Apfel"


class Model:
    """Answers every call of the application and remembers what it was sent."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        self.tidy = True

    def sent(self, schema: str) -> list[str]:
        return [text for name, text in self.requests if name == schema]

    def answer(self, payload: dict) -> str:
        response_format = payload.get("response_format")
        text = payload["messages"][-1]["content"]
        if response_format is None:
            self.requests.append(("summary", text))
            return "Man hat miteinander geredet."
        schema = response_format["json_schema"]["name"]
        self.requests.append((schema, text))
        properties = response_format["json_schema"]["schema"]["properties"]
        opening = "[world_state]" in text and "Die Schenke ist voll." in text
        if schema == "story_initialization":
            return json.dumps(
                {
                    "narration": "Die Schenke ist voll.",
                    "continuation_options": [],
                    "suggested_title": "Die Schenke",
                }
            )
        if schema == "story_generation":
            return json.dumps(
                {"narration": "Der Abend vergeht ruhig.", "continuation_options": []}
            )
        if schema.startswith("turn_changes"):
            found = self._opening() if opening else {}
            return json.dumps({name: found.get(name, []) for name in properties})
        if schema == "world_tidy":
            return json.dumps({"obsolete": self._obsolete(text)})
        if schema == "main_quest_next":
            return json.dumps({"title": "Weg", "description": "Fort.", "stages": []})
        return json.dumps({"achieved": [], "outcome": "open", "quote": ""})

    def _obsolete(self, text: str) -> list[dict]:
        """Everything that matters here, once the facts are old enough."""
        if not self.tidy or "[facts]" not in text:
            return []
        return [
            {"handle": line.split(":", 1)[0], "reason": "erledigt"}
            for line in text.splitlines()
            if line[:1] in "fi" and any(k in line for k in (DEBT, SECRET, APPLE))
        ]

    def _opening(self) -> dict[str, list]:
        def entity(ref: str, kind: str, label: str) -> dict:
            return {
                "local_ref": ref,
                "kind": kind,
                "label": label,
                "same_as": None,
                "item_type": "ding" if kind == "item" else None,
                "description": "",
                "profile": None,
                "conditions": [],
                "aliases": [],
                "evidence": "Die Schenke ist voll.",
            }

        def link(source: str, target: str, kind: str) -> dict:
            return {
                "source_ref": source,
                "target_ref": target,
                "kind": kind,
                "quantity": None,
                "description": "",
                "evidence": "Die Schenke ist voll.",
            }

        def fact(statement: str, subject: str, knower: str | None) -> dict:
            return {
                "statement": statement,
                "subject_ref": subject,
                "lifetime": "dauerhaft",
                "known_by": [knower] if knower else [],
                "secret": knower is not None,
                "evidence": "Die Schenke ist voll.",
            }

        return {
            "new_entities": [
                entity("c1", "character", "Mira"),
                entity("c2", "character", "Wirt"),
                entity("l1", "location", "Schenke"),
                entity("i1", "item", APPLE),
            ],
            "added_links": [
                link("Mira", "Schenke", "located_in"),
                link("Wirt", "Schenke", "located_in"),
                link("Mira", APPLE, "possesses"),
            ],
            "added_facts": [fact(DEBT, "Mira", None), fact(SECRET, "Wirt", "Wirt")],
            "scene": [{"reference": "Schenke", "evidence": "Die Schenke ist voll."}],
        }


@pytest.fixture
def model():
    stand_in = Model()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            body = json.dumps(
                {
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": stand_in.answer(payload)},
                        }
                    ]
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    stand_in.url = f"http://127.0.0.1:{server.server_address[1]}/v1"
    yield stand_in
    server.shutdown()
    server.server_close()


@pytest.fixture
def settings(model, tmp_path):
    """The shipped configuration, pointed at the stand-in and a schema of its own."""
    if not POSTGRES_DSN:
        pytest.skip("STORY_GAME_POSTGRES_DSN ist für den PostgreSQL-Test nicht gesetzt")
    llm = (BACKEND / "configs" / "llm.toml").read_text(encoding="utf-8")
    llm = llm.replace("http://host.docker.internal:1234/v1", model.url)
    app_config = (BACKEND / "configs" / "app.toml").read_text(encoding="utf-8")
    app_config = app_config.replace(
        "[scene_image]\nenabled = true", "[scene_image]\nenabled = false"
    ).replace('"logs/', f'"{tmp_path.as_posix()}/')
    (tmp_path / "llm.toml").write_text(llm, encoding="utf-8")
    (tmp_path / "app.toml").write_text(app_config, encoding="utf-8")

    schema = f"tidying_{uuid4().hex[:8]}"
    connections = PostgresConnectionFactory(POSTGRES_DSN)
    with connections.connect() as connection:
        connection.execute(f"CREATE SCHEMA {schema}")
    separator = "&" if "?" in POSTGRES_DSN else "?"
    yield ApiSettings(
        postgres_dsn=f"{POSTGRES_DSN}{separator}options=-csearch_path%3D{schema}",
        prompt_root=str(BACKEND / "prompts"),
        config_path=str(tmp_path / "app.toml"),
        llm_config_path=str(tmp_path / "llm.toml"),
        auto_migrate=True,
        auth_client_secret="test-only",
    )
    with connections.connect() as connection:
        connection.execute(f"DROP SCHEMA {schema} CASCADE")


def _finished(client: TestClient, headers: dict, run_id: str, accepted) -> str:
    assert accepted.status_code == 202, accepted.text
    input_id = accepted.json()["input_id"]
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        status = client.get(
            f"/api/v1/runs/{run_id}/inputs/{input_id}", headers=headers
        ).json()
        if status["status"] != "pending":
            assert status["status"] == "done", status
            return input_id
        time.sleep(0.02)
    raise AssertionError("Der Zug ist nicht fertig geworden")


def _play(client: TestClient, headers: dict, run_id: str) -> str:
    accepted = client.post(
        f"/api/v1/runs/{run_id}/turns",
        json={"player_input": "GEHEIMEEINGABE"},
        headers=headers,
    )
    return _finished(client, headers, run_id, accepted)


def _world(client: TestClient, headers: dict, run_id: str) -> dict:
    return client.get(f"/api/v1/runs/{run_id}", headers=headers).json()["game_state"][
        "world"
    ]


def _inactive(world: dict) -> dict[str, int]:
    """Statement or label of everything that is no longer active, and since when."""
    return {
        item.get("statement", item.get("label")): item["inactive_at"]
        for item in (*world["facts"], *world["entities"])
        if item["inactive_at"] is not None
    }


def _start(client: TestClient, headers: dict) -> str:
    proposal = client.post(
        "/api/v1/runs/proposals",
        json={
            "initial_prompt": "Mira sitzt in der Schenke.",
            "control_mode": "player",
            "controllable_characters": [{"name": "Mira"}],
        },
        headers=headers,
    )
    assert proposal.status_code == 201, proposal.text
    proposal = proposal.json()
    confirmed = client.post(
        "/api/v1/runs",
        json={
            "proposal_id": proposal["proposal_id"],
            "run_name": "Die Schenke",
            "character_decisions": [
                {
                    "entity_id": entity["id"],
                    "role": "player" if entity["label"] == "Mira" else "npc",
                }
                for entity in proposal["world"]["entities"]
                if entity["kind"] == "character"
            ],
        },
        headers=headers,
    )
    assert confirmed.status_code == 201, confirmed.text
    draft = confirmed.json()["game_run"]["id"]
    return client.post(f"/api/v1/runs/{draft}/playthroughs", headers=headers).json()[
        "game_run"
    ]["id"]


def test_old_entries_are_tidied_stay_gone_after_a_reload_and_return_on_rewind(
    model, settings
) -> None:
    with TestClient(create_app(settings=settings)) as client:
        headers = sign_in(client, "admin")
        changed = client.put(
            "/api/v1/admin/settings/story-summary",
            json={"interval": 3},
            headers=headers,
        )
        assert changed.status_code == 200, changed.text
        run_id = _start(client, headers)

        for _turn in range(1, 12):
            _play(client, headers, run_id)
        world = _world(client, headers, run_id)
        assert _inactive(world) == {}
        # Turns 6 and 9 had a summary and offered the apple alone.
        early = model.sent("world_tidy")
        assert len(early) == 2
        assert all("[facts]" not in text and APPLE in text for text in early)

        twelfth = _play(client, headers, run_id)
        world = _world(client, headers, run_id)
        assert _inactive(world) == {DEBT: 12, SECRET: 12, APPLE: 12}
        asked = model.sent("world_tidy")[-1]
        assert f"{SECRET} (wissen: Wirt) [geheim]" in asked
        assert all("GEHEIMEEINGABE" not in text for text in model.sent("world_tidy"))

    # Loaded anew from the database by a new application.
    with TestClient(create_app(settings=settings)) as client:
        headers = sign_in(client, "admin")
        assert _inactive(_world(client, headers, run_id)) == {
            DEBT: 12,
            SECRET: 12,
            APPLE: 12,
        }
        before = len(model.requests)
        _play(client, headers, run_id)
        sent = model.requests[before:]
        story = next(text for name, text in sent if name == "story_generation")
        extraction = [text for name, text in sent if name.startswith("turn_changes")]
        for text in (story, *extraction):
            assert DEBT not in text and SECRET not in text and APPLE not in text

        # Narrating turn 12 again rewinds to before it; this time nothing goes.
        model.tidy = False
        replayed = client.post(
            f"/api/v1/runs/{run_id}/inputs/{twelfth}/replay", json={}, headers=headers
        )
        _finished(client, headers, run_id, replayed)
        world = _world(client, headers, run_id)
        assert _inactive(world) == {}
        assert len(world["knowledge"]) == 1
