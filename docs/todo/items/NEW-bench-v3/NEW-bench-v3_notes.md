# NEW-bench-v3 — Vergleichs-Tool: Variante V3 (zweistufig mit Register)

## State

- Goal/Status: Schritt 3 umgesetzt und getestet (Tool-Tests 99 grün); wartet auf Bestätigung und eine echte Messung durch den Owner. (2026-12-18)
- Next step: Owner misst `run --variants V0,V1,V2,V3` (siehe „Erster echter Lauf“ in `docs/tools/extraction-bench.md`); danach Auswertung und Entscheidung. (2026-12-18)
- Open:
  - Nicht gegen echtes LM Studio und die Spieldatenbank erprobt. (2026-12-18)
  - Ob Schritt 1 mit dem Register die richtigen Handles nennt und die zwei Aufrufe zusammen schneller sind als V0, zeigt erst die Messung. (2026-12-18)
- Decided:
  - Register, Schema `turn_events` und Prompts liegen im Tool (`register.py`, `prompts/v3_*.md`); das Backend ist unverändert. (2026-12-18)
  - Nachschlagen = `trim_excerpt` mit zusätzlichem Parameter `extra_seeds`; ohne Parameter ist das Ergebnis identisch zu V2. (2026-12-18)
- References: STORY-020 (Spec), TASK-083, NEW-bench-v1-v2, docs/tools/extraction-bench.md

## 2026-12-18 — Umsetzung Schritt 3

### Decided

- **Register:** eine Zeile je Entität der vollen Projektion: `eN Art Name | Alias; Alias` (aus `entity_shapes`), Handles unverändert.
- **Schritt 1:** eigener Aufruf über `ModelRunner.complete` (Schritt `events`) mit Schema `turn_events` (`events`: `title`, `handles`, `new`, `evidence`), gleiche Auflösung von Modell, Temperatur und Limit (`GenerationTask.EXTRACTION`). Prompt `prompts/v3_schritt1.md`.
- **Ereignisliste in Schritt 2:** `TurnExtractionRequest` hat nur `world_state` und `narration`; die Liste hängt deshalb als Abschnitt `[events]` an den Weltausschnitt (Bezeichnung, Handles, neu ja/nein; ohne Zitat). Das Backend bleibt unverändert; der Belege-Abgleich nutzt weiter nur die Erzählung.
- **Nachschlagen:** nur Handles aus `entity_handles` zählen; alles andere (erfunden, `l…`, `f…`) ist „unbekannt“, wird ignoriert und gezählt (`two_step.unknown_handles`).
- **Schritt 1 scheitert:** Lauf mit `result.valid=false`, Fehlerart aus dem Aufruf, nur der Aufruf `events` in `calls`; kein Rückfall. Schritt 2 scheitert: beide Aufrufe bleiben stehen.
- **Benchmarks:** `calls` mit `step` `events`/`extraction`, `duration_s` und Denken als Summe; neues Feld `two_step` (`events`, `new_events`, `handles`, `unknown_handles`, `register_entries`). Titel, Zitate und Prompts nur in `bench.content.jsonl` (Wächtertest). Report: Teilschritte und Summe je Lauf, Zeile „Schritt 1“.
- **Prompt V3 Schritt 2:** V1-Prompt plus `v3_schritt2.md` (Hinweis auf `[events]`, zugeschnittenen Ausschnitt, Ereignisliste ist Hilfe, kein Beleg). V2-Zusatz wird nicht angehängt, weil `v3_schritt2.md` den Zuschnitt selbst beschreibt.

### Open

- Zeigt Schritt 1 mit leerer Ereignisliste, läuft Schritt 2 trotzdem (ein zweiter Aufruf); ob das sinnvoll ist, zeigt die Messung.
- Handles aus Schritt 1, die Beziehungen oder Tatsachen nennen (`l…`/`f…`), werden nicht ausgewertet.
- Keine Architekturregel kollidiert; Spiel-Prompt und Backend unverändert.

### Tests

- `python -m pytest tools/tests -q`: 99 passed (11 neu in `test_extraction_bench_v3.py`, eine Erwartung in `test_extraction_bench.py` auf V3 erweitert). Backend nicht berührt, nicht neu gelaufen.
