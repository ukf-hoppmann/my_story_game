# NEW-zug-hintergrund — Storyzug im Hintergrund ausführen (Backend/API)

## State

- Goal/Status: Umgesetzt und verifiziert (Backend inkl. Postgres und Frontend grün); wartet auf Bestätigung.
- Next step: Eigentümer bestätigt; danach `NEW-frontend-hintergrundzug`.
- Open:
  - Keine (2026-12-17)
- Decided:
  - `StoryTurn` bekommt das optionale Feld `input_id`; der Postgres-Leser füllt es per Join über `player_inputs.turn_id`, der Commit setzt es (2026-12-17)
  - Port `PlayerInputStore` bekommt `archive_failed(run_id)`; die Fehlerspalten werden dabei geleert, weil die Tabelle sie nur bei `failed` erlaubt (2026-12-17)
  - `PlayStoryTurnRequest` trägt nur `input_id`; der Text kommt aus der gespeicherten Eingabe, eine nicht mehr `pending` Eingabe ergibt `RunConflict` (2026-12-17)
  - Fehlerbehandlung (`failed` mit Fehlerart, `internal_error` bei Exception) liegt in `ExecuteStoryTurn`; der Runner fängt Exceptions im Worker (2026-12-17)
  - `GET …/inputs/{input_id}` liefert bei `done` den aktuellen Zustand (`state`); Fortsetzungsoptionen, Änderungsanzahl und Summary-Fehler kommen aus dem Speicher des Runners und fehlen nach einem Neustart (2026-12-17)
  - Frontend minimal: `playTurn` in `client.ts` sendet, fragt alle 2 s ab und liefert das Ergebnis wie zuvor; Fehler werden als `ApiError` mit `code = Fehlerart` geworfen (2026-12-17)
- References: Spec NEW-hintergrundzug_spec.md; `NEW-eingabe-speichern`; `NEW-frontend-hintergrundzug`

State confirmed after entry 2026-12-17 — Umsetzung (0000000000)

State confirmed after entry 2026-12-17 — Umsetzung (03d18ab2eab2)

## 2026-12-17 — Umsetzung

### Discussed

- Wo das Archivieren einer `failed`-Eingabe hingehört: als schmale Port-Methode `archive_failed`, aufgerufen von `SubmitStoryTurn` unmittelbar vor `create_pending`. Beides sind zwei Aufrufe, keine Transaktion (Architektur Regel 5); wer das Rennen um den einen `pending`-Platz verliert, bekommt `turn_in_progress`.
- Wie ein Zug zu seiner `input_id` kommt (GameDocument/StoryTurnModel): Alternative wäre eine Zuordnung in einem eigenen Lese-Leaf gewesen; gewählt wurde das Feld am `StoryTurn`, weil jeder Lesepfad (Run laden, Zugergebnis, Konfigurationsänderung) es dann ohne Zusatzaufrufe hat.
- Frontend: Statt UI-Umbau bleibt `playTurn` aus Sicht von Play.tsx synchron (Absenden, Abfragen, Ergebnis); die eigentliche UI folgt in `NEW-frontend-hintergrundzug`.

### Decided

- Siehe Kopf.
- Abgelehnt: Fehlerbehandlung in `PlayStoryTurn` belassen (Vorgänger-Übergangslösung); sie liegt jetzt im Ausführer.

### Open

- Keine.
