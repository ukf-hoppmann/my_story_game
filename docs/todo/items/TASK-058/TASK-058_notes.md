# TASK-058 — Storyzug im Hintergrund ausführen (Backend/API)

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - `StoryTurn` bekommt das optionale Feld `input_id`; Postgres-Leser füllt es per Join, der Commit setzt es (2026-12-17)
  - Port `PlayerInputStore` bekommt `archive_failed(run_id)` (2026-12-17)
  - `PlayStoryTurnRequest` nennt Run, Aufrufer und `input_id`, der Text kommt aus der gespeicherten Eingabe; nicht mehr `pending` ergibt `RunConflict` (2026-12-17)
  - Fehlerbehandlung liegt in `ExecuteStoryTurn`; der Runner fängt Exceptions im Worker (2026-12-17)
  - `GET …/inputs/{input_id}` liefert bei `done` den aktuellen Zustand; Änderungsanzahl, Summary-Fehler und die Vorschläge in dieser Antwort fehlen nach einem Neustart (2026-12-17)
  - Die letzten Fortsetzungsvorschläge stehen am Run und kommen über `GET /runs/{run_id}`, auch nach Neuladen und Neustart (`TASK-073`) (2026-12-25)
- References: Spec STORY-016_spec.md; `TASK-057`; `TASK-059`; `TASK-073`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (34480058e0b0)

## 2026-12-17 — Umsetzung

### Discussed

- Wo das Archivieren einer `failed`-Eingabe hingehört: als schmale Port-Methode `archive_failed`, aufgerufen von `SubmitStoryTurn` unmittelbar vor `create_pending`. Beides sind zwei Aufrufe, keine Transaktion (Architektur Regel 5); wer das Rennen um den einen `pending`-Platz verliert, bekommt `turn_in_progress`.
- Wie ein Zug zu seiner `input_id` kommt: Alternative wäre eine Zuordnung in einem eigenen Lese-Leaf gewesen; gewählt wurde das Feld am `StoryTurn`, weil jeder Lesepfad es dann ohne Zusatzaufrufe hat.
- Frontend: Statt UI-Umbau bleibt `playTurn` aus Sicht von Play.tsx synchron (Absenden, Abfragen, Ergebnis); die eigentliche UI folgt in `TASK-059`.

### Decided

- Abgelehnt: Fehlerbehandlung in `PlayStoryTurn` belassen (Vorgänger-Übergangslösung); sie liegt jetzt im Ausführer.
- `StoryTurn` bekommt das optionale Feld `input_id`; der Postgres-Leser füllt es per Join über `player_inputs.turn_id`, der Commit setzt es.
- Port `PlayerInputStore` bekommt `archive_failed(run_id)`; die Fehlerspalten werden dabei geleert, weil die Tabelle sie nur bei `failed` erlaubt.
- `PlayStoryTurnRequest` trägt nur `input_id`; der Text kommt aus der gespeicherten Eingabe, eine nicht mehr `pending` Eingabe ergibt `RunConflict`.
- Fehlerbehandlung (`failed` mit Fehlerart, `internal_error` bei Exception) liegt in `ExecuteStoryTurn`; der Runner fängt Exceptions im Worker.
- `GET …/inputs/{input_id}` liefert bei `done` den aktuellen Zustand (`state`); Fortsetzungsoptionen, Änderungsanzahl und Summary-Fehler kommen aus dem Speicher des Runners und fehlen nach einem Neustart.
- Frontend minimal: `playTurn` in `client.ts` sendet, fragt alle 2 s ab und liefert das Ergebnis wie zuvor; Fehler werden als `ApiError` mit `code = Fehlerart` geworfen.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung.
- Überholt: Das blockierende `playTurn` im Frontend war eine Zwischenlösung; `TASK-059` hat es ersetzt.
- Überholt: Fortsetzungsvorschläge gehen nicht mehr verloren, sie werden mit dem Zug am Run gespeichert (Migration 016).
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
