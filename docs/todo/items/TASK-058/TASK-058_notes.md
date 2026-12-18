# TASK-058 — Storyzug im Hintergrund ausführen (Backend/API)

## State

- Goal/Status: Umgesetzt, verifiziert (Backend inkl. Postgres und Frontend grün) und bestätigt; abgeschlossen. (2026-12-18)
- Next step: Keiner.
- Open:
  - Keine (2026-12-17)
- Decided:
  - `StoryTurn` bekommt das optionale Feld `input_id`; Postgres-Leser füllt es per Join, der Commit setzt es (2026-12-17)
  - Port `PlayerInputStore` bekommt `archive_failed(run_id)` (2026-12-17)
  - `PlayStoryTurnRequest` trägt nur `input_id`; nicht mehr `pending` ergibt `RunConflict` (2026-12-17)
  - Fehlerbehandlung liegt in `ExecuteStoryTurn`; der Runner fängt Exceptions im Worker (2026-12-17)
  - `GET …/inputs/{input_id}` liefert bei `done` den aktuellen Zustand; transiente Ergebnisse fehlen nach einem Neustart (2026-12-17)
  - Frontend minimal: `playTurn` fragt alle 2 s ab, Fehler als `ApiError` mit `code = Fehlerart` (2026-12-17)
- References: Spec STORY-016_spec.md; `TASK-057`; `TASK-059`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (e96d51c2f70e)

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

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf sagte „wartet auf Bestätigung“; der Task ist bestätigt und abgeschlossen.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
