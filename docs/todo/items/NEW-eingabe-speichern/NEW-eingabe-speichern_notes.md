# NEW-eingabe-speichern — Spielereingabe sofort speichern

## State

- Goal/Status: Umgesetzt und verifiziert (alle Backend-Tests grün, Postgres-Tests ausgeführt); wartet auf Bestätigung.
- Next step: Eigentümer bestätigt; danach `NEW-zug-hintergrund`.
- Open:
  - Keine (2026-12-17)
- Decided:
  - Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an (2026-12-17)
  - `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist (2026-12-17)
  - Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed` (Fehlerart des Fehlers, sonst `internal_error`), damit der Run nicht blockiert (2026-12-17)
- References: Spec NEW-hintergrundzug_spec.md; `NEW-zug-hintergrund`

State confirmed after entry 2026-12-17 — Umsetzung (126abf6a20eb)

## 2026-12-17 — Umsetzung

### Discussed

- Fehlerart ist im Port ein freier Text (`PlayerInputFailure.kind`), damit `model_timeout`, `interrupted` und `internal_error` des nächsten Tasks ohne Port-Änderung passen.
- Wäre `PlayStoryTurn` bei `Failure` nicht auf `failed` gegangen, hätte die einzige erlaubte `pending`-Eingabe den Run blockiert; deshalb schon jetzt.

### Decided

- Siehe Kopf.

### Open

- Keine.
