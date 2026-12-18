# NEW-bench-grundgeruest — Vergleichs-Tool: Basisrevision im Log, Laden, V0, Benchmarks und Report

## State

- Goal/Status: Schritt 1 umgesetzt und getestet (Backend 1374 grün, Tool-Tests 80 grün); wartet auf Bestätigung und eine echte Messung durch den Owner. (2026-12-18)
- Next step: Owner prüft, misst V0 mit LM Studio und Datenbank; danach `NEW-bench-v1-v2`. (2026-12-18)
- Open:
  - Echter Lauf gegen LM Studio und die Spieldatenbank ist hier nicht möglich und noch nicht erprobt. (2026-12-18)
  - Für ältere Züge könnte die Basisrevision exakt aus `story_turns` kommen statt geschätzt; die Spec verlangt die Schätzung, daher nicht eingebaut. (2026-12-18)
- Decided:
  - `base_revision` steht in `extract_story_turn_changes.request`, nicht in `play_story_turn.start`. (2026-12-18)
  - Referenz „im Spiel freigegeben“ aus dem Unterschied zweier Revisionen, weil Freigaben nicht gespeichert werden. (2026-12-18)
  - Varianten als Registry (Ausschnitt-Bau + Prompt + Aufruffolge); Handles bleiben die der vollen Projektion. (2026-12-18)
- References: STORY-020 (Spec), TASK-083, docs/tools/extraction-bench.md

State confirmed after entry 2026-12-18 — Umsetzung Schritt 1 (b608d1575135)

## 2026-12-18 — Umsetzung Schritt 1

### Decided

- **Stelle für `base_revision`:** die Zeile `extract_story_turn_changes.request`. Dort steht schon der Verweis auf die Inhaltsdatei (`content`), über den das Tool Erzählung und Revision verbindet; `play_story_turn.start` entsteht vor dem Laden der Revision und hat keine Inhaltsverknüpfung. `ExtractStoryTurnChangesRequest` bekommt das optionale Feld `base_revision` (Zahl), `PlayStoryTurn` füllt es mit `state.revision.value`. Der Application-Code bleibt beim Port `DiagnosticsLog`; ohne Wert fehlt das Feld. Tests in `test_extraction_shape_trace.py` und `test_play_story_turn.py`.
- **Modell und Limit wie im Spiel:** das Tool nutzt `ManagedGenerationConfigurationResolver` mit den gespeicherten Modelleinstellungen der Datenbank und `llm.toml` (nicht nur die Datei), und den Prompt-Katalog der Datenbank. `--max-tokens` überschreibt nur das Limit.
- **Messung:** das Tool ruft `build_request`/`parse_response` des Wire-Schemas und den OpenAI-Client direkt auf und liest die Roh-Antwort über einen HTTP-Hook (Token, Denken, `finish_reason`); der Adapter des Backends gäbe das nicht her. Denkmessung mit `measure_reasoning` (wie `llm.reasoning_shape`).
- **Freigabe-Prüfung:** `ApproveStoryTurnChanges` auf dem Zustand der Basisrevision, ohne Speichern; der Ablehnungscode kommt aus dem aufgefangenen `ProposalRejected`. Hinweis: unbekannte Handles verwirft das Backend einzeln (Übergangsregel), das Ergebnis gilt dann als angenommen.
- **Referenz aus dem Spiel:** nicht gespeichert, daher aus dem Unterschied der Welten der Basis- und Folgerevision (über `player_inputs.turn_id` → `story_turns`); leer, wenn der Zug nie festgeschrieben wurde.
- **Zusatz:** `world_matches_log` vergleicht den nachgebauten Weltausschnitt mit dem im Log, um eine falsche (geschätzte) Revision zu erkennen.

### Open

- Keine Architekturregel kollidiert. Das Tool liegt außerhalb der Scopes; das Backend importiert es nicht (bestehender Test).
- Nicht erprobt gegen echte DB und echtes LM Studio.

### Tests

- Backend: 1374 passed, 111 skipped. Tool: `python -m pytest tools/tests -q` 80 passed (25 neu für das Tool).
