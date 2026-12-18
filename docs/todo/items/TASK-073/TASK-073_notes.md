# TASK-073 — Fortsetzungsvorschläge des letzten Zugs persistieren

## State

- Goal/Status: Abgeschlossen; vom Owner am 2026-12-18 bestätigt und auf `main` (2026-12-18).
- Next step: Keiner (2026-12-18).
- Open:
  - Keine (2026-12-18).
- Decided:
  - Ablage als Spalte am Run (`game_runs`, Migration 016), nur der letzte Satz zählt (2026-12-18).
  - Nach „Ab hier neu erzählen“ werden die Vorschläge geleert (2026-12-18).
  - `llm-integration.md` §5/§5a und `persistence.md` sind ergänzt (2026-12-18).
  - Ein Playthrough übernimmt die Vorschläge seines Entwurfs (2026-12-18).
- References: Spec TASK-073_spec.md; TASK-033, TASK-034, STORY-017

State confirmed after entry 2026-12-18 — Abschluss (859f4f8564fe)

## 2026-12-18 — Ablage, Zurückspulen und Architektur

### Discussed

- Befund: Vorschläge der Eröffnung leben nur im Wizard-Cache (verworfen beim Bestätigen), die regulärer Züge nur in `BackgroundTurnRunner._results` (max. 200, weg beim Neustart). `Play.tsx` hält sie lokal; nach dem Neuladen gibt es keine Quelle.
- Ablage: (a) Spalte am Run — ein Ort, wird im selben Commit wie der Zug geschrieben; (b) an der Spielereingabe plus Run für die Eröffnung — hält einen Verlauf je Zug, aber ohne erkennbaren Nutzen und mit mehr Aufwand.
- Nach dem Zurückspulen: leeren (die alten passen nicht zum zurückgespulten Stand) oder den Zug neu erzählen lassen (geschieht ohnehin).
- Architektur: §5/§5a verbietet nur die Speicherung als Teil von `GameState`/`StoryTurn`; eine eigene Ablage daneben widerspricht dem Wortlaut nicht, das Wort „transient“ passt aber nicht mehr.

### Decided

- Spalte am Run (a), Begründung: einfach, atomar mit dem Zug.
- Nach dem Zurückspulen leer; der neu erzählte Zug setzt sie neu.
- §5/§5a wird ergänzt (Regel 8 freigegeben vom Owner).

### Open

- Keine.

## 2026-12-18 — Umsetzung

### Discussed

- Beim Umsetzen fiel auf: Gespielt wird im Playthrough, der aus dem Entwurf (Draft) abgezweigt wird. Die Vorschläge der Eröffnung müssen daher beim Abzweigen mit kopiert werden, sonst fehlen sie genau dort.
- `GameRunCreator.create` schreibt die Spalte nur bei nicht leerem Satz, damit die Migrationstests, die Runs auf älterem Schema anlegen, unverändert laufen.

### Decided

- `StartPlaythrough` liest die Vorschläge des Entwurfs über `ContinuationOptionsReader` und gibt sie an `CreateGameRun` weiter.
- Nur `GET /runs/{id}` füllt `GameDocument.continuation_options`; Bestätigen und Abzweigen liefern `[]`, das Frontend lädt den Run ohnehin neu.
- `TurnResultModel.continuation.options` und `BackgroundTurnRunner` bleiben unverändert.
- Backend-Tests: 1226 grün (mit lokalem Postgres), Frontend: 276 Tests grün, `tsc -b` sauber. Nicht geprüft: Lauf gegen echte Modelle und Browser.

### Open

- Keine.

## 2026-12-18 — Abschluss

### Decided

- Der Owner bestätigt `TASK-073` als abgeschlossen; Code und Doku sind auf `main` (Merge `649306c`).
