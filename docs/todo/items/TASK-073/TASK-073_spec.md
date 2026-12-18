# TASK-073 — Spec: Fortsetzungsvorschläge persistieren

## Ziel

Die Fortsetzungsvorschläge (`continuation_options`) des letzten Zugs bzw. der Eröffnung bleiben am Run gespeichert und sind nach einem Neuladen der Seite wieder da.

## Entwurf

- **Ablage:** neue Spalte `game_runs.continuation_options` (JSONB, Liste von Strings, Standard `[]`) per Migration `016`. Es gilt immer nur der letzte Satz.
- **Nicht kanonisch:** weder in `GameRun`/`GameState`/`StoryTurn` noch in Kontextauswahl, Extraktion oder Zusammenfassung. Die Domain-Typen bleiben unverändert; die Spalte wird über enge Ports gelesen und geschrieben.
- **Schreiben:**
  - Eröffnung: beim Anlegen des Runs (`ConfirmGameRunProposal` → Run-Anlage) wird der Satz aus dem gecachten Vorschlag mit gespeichert; `CachedGameRunProposal` trägt ihn dafür.
  - Reguläre Züge: `CompletedTurnPersistenceRequest` trägt den Satz; `commit_turn` schreibt ihn in derselben Transaktion wie den Zug.
  - Fehlgeschlagene Züge ändern ihn nicht (der Zustand bleibt unverändert, die Vorschläge passen weiter).
- **Leeren:** `rewind` setzt ihn in seiner Transaktion auf `[]` (Zurückspulen, „Ab hier neu erzählen“). Der neu erzählte Zug setzt ihn neu.
- **Lesen:** schmaler Port `ContinuationOptionsReader`; `GET /runs/{run_id}` liefert `GameDocument.continuation_options: list[str]` neben `open_input` (nicht in `GameStateModel`).
- **Frontend:** `Play.tsx` nimmt die Vorschläge aus dem geladenen Dokument statt aus lokalem Zustand; die Chips bleiben während eines laufenden Zugs ausgeblendet.
- **Unverändert:** `TurnResultModel.continuation.options` und `BackgroundTurnRunner` bleiben, wie sie sind (kurzlebige Zug-Antwort).
- **Architektur:** `llm-integration.md` §5/§5a um einen Satz ergänzen: nicht kanonisch, einmal je Run gehalten, jederzeit ersetzbar, nie Teil von `GameState`/`StoryTurn`. Außerdem `persistence.md` (Verantwortlichkeit „Vorschläge je Run“), `interfaces/http-api.md`, `interfaces/persistence.md` und die Kataloge.

## Betroffene Stellen

`Backend/src/story_game/infrastructure/persistence/postgres/store.py` und `migrations/`, `application/game_models.py`, `application/ports.py`, `application/confirm_game_run_proposal.py`, `application/play_story_turn.py`, `api/schemas/state.py`, `api/mappers/state.py`, `api/routers/runs.py`, `Frontend-Web/src/api/types.ts`, `Frontend-Web/src/routes/Play/Play.tsx`.

## Abnahme

Siehe Completion criteria von `TASK-073`.
