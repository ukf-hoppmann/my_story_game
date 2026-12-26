"""A broken stored state is reported as such when a run's settings are changed."""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("psycopg")

from dataclasses import replace  # noqa: E402

from story_game.api.app import _compose_game_state_operations  # noqa: E402
from story_game.api.dependencies import get_current_initiator  # noqa: E402
from story_game.application import RunInitiator  # noqa: E402
from story_game.application.diagnostics import NullDiagnosticsLog  # noqa: E402
from story_game.infrastructure.llm import FilePromptPackageCatalog  # noqa: E402
from story_game.infrastructure.persistence.postgres import PostgresGameStore  # noqa: E402
from tests.api.test_api import PROMPT_ROOT, MemoryGameStore, build_dependencies, dev_identity_app  # noqa: E402
from tests.ids import sid  # noqa: E402
from tests.persistence.test_postgres_persistence import (  # noqa: E402,F401
    _break_stored_state,
    _delete_run,
    initial,
    postgres_store,
)


def test_changing_the_settings_of_a_broken_run_is_a_consistency_failure(postgres_store) -> None:  # noqa: F811
    _, connections = postgres_store
    run_id = sid(f"integration-{uuid4()}")
    run, state = initial(run_id)

    class _BreaksAfterTheLoad(PostgresGameStore):
        """The route loads the state first and would report the damage there;
        it has to be found by the write itself."""

        def load_state(self, run_id, *, revision=None):  # type: ignore[no-untyped-def]
            return state

    store = _BreaksAfterTheLoad(connections)
    dependencies = replace(
        build_dependencies(MemoryGameStore()),
        operations=_compose_game_state_operations(
            store, FilePromptPackageCatalog(PROMPT_ROOT), NullDiagnosticsLog()
        ),
    )
    app = dev_identity_app(dependencies)
    owner = run.members[0]
    app.dependency_overrides[get_current_initiator] = lambda: RunInitiator(
        owner.issuer, owner.subject
    )

    try:
        store.create(run, state)
        _break_stored_state(connections, run_id)
        with TestClient(app) as client:
            response = client.patch(
                f"/api/v1/runs/{run_id.value}/configuration",
                json={
                    "base_revision": 1,
                    "language": "de",
                    "prompt_profile": {
                        "genre": "fantasy",
                        "tone": "serious",
                        "prose_style": "descriptive",
                        "perspective": "third_person_limited",
                        "pacing": "slow",
                        "length": "long",
                        "player_agency": "guided",
                        "consequence": "forgiving",
                        "challenge": "narrative",
                        "content_profile": "family",
                    },
                },
            )
    finally:
        _delete_run(connections, run_id)

    assert response.status_code == 500, response.json()
    assert response.json()["error"] == "persistence_consistency_failed"
