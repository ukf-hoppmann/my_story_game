# TASK-057 — Spielereingabe sofort speichern

## State

- Goal/Status: Umgesetzt und verifiziert (alle Backend-Tests grün, Postgres-Tests ausgeführt); wartet auf Bestätigung.
- Next step: Eigentümer bestätigt; danach `TASK-058`.
- Open:
  - Keine (2026-12-17)
- Decided:
  - Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an (2026-12-17)
  - `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist (2026-12-17)
  - Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed`, damit der Run nicht blockiert (2026-12-17)
- References: Spec STORY-016_spec.md; `TASK-058`

State confirmed after entry 2026-12-17 — Umsetzung (d4f19767a4bc)

## 2026-12-17 — Umsetzung

### Discussed

- Fehlerart ist im Port ein freier Text (`PlayerInputFailure.kind`), damit `model_timeout`, `interrupted` und `internal_error` des nächsten Tasks ohne Port-Änderung passen.
- Wäre `PlayStoryTurn` bei `Failure` nicht auf `failed` gegangen, hätte die einzige erlaubte `pending`-Eingabe den Run blockiert; deshalb schon jetzt.

### Decided

- Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an.
- `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist.
- Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed` (Fehlerart des Fehlers, sonst `internal_error`), damit der Run nicht blockiert.
