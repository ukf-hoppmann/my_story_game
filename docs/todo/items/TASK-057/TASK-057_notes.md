# TASK-057 — Spielereingabe sofort speichern

## State

- Goal/Status: Umgesetzt, verifiziert (alle Backend-Tests grün, Postgres-Tests ausgeführt) und bestätigt; abgeschlossen. (2026-12-18)
- Next step: Keiner (Folgetasks `TASK-058`, `TASK-059` sind ebenfalls abgeschlossen).
- Open:
  - Keine (2026-12-17)
- Decided:
  - Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an (2026-12-17)
  - `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist (2026-12-17)
  - Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed`, damit der Run nicht blockiert (2026-12-17)
- References: Spec STORY-016_spec.md; `TASK-058`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (56029465dd61)

## 2026-12-17 — Umsetzung

### Discussed

- Fehlerart ist im Port ein freier Text (`PlayerInputFailure.kind`), damit `model_timeout`, `interrupted` und `internal_error` des nächsten Tasks ohne Port-Änderung passen.
- Wäre `PlayStoryTurn` bei `Failure` nicht auf `failed` gegangen, hätte die einzige erlaubte `pending`-Eingabe den Run blockiert; deshalb schon jetzt.

### Decided

- Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an.
- `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist.
- Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed` (Fehlerart des Fehlers, sonst `internal_error`), damit der Run nicht blockiert.

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf sagte „wartet auf Bestätigung“; der Task ist bestätigt und abgeschlossen.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
