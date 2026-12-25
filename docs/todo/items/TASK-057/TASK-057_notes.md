# TASK-057 — Spielereingabe sofort speichern

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine.
- Decided:
  - Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an (2026-12-17)
  - `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist (2026-12-17)
  - `SubmitStoryTurn` legt die Eingabe an, `ExecuteStoryTurn` setzt sie bei Fehlschlag auf `failed` (`TASK-058`) (2026-12-25)
- References: Spec STORY-016_spec.md; `TASK-058`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (0ea4d874bb88)

## 2026-12-17 — Umsetzung

### Discussed

- Fehlerart ist im Port ein freier Text (`PlayerInputFailure.kind`), damit `model_timeout`, `interrupted` und `internal_error` des nächsten Tasks ohne Port-Änderung passen.
- Wäre `PlayStoryTurn` bei `Failure` nicht auf `failed` gegangen, hätte die einzige erlaubte `pending`-Eingabe den Run blockiert; deshalb schon jetzt.

### Decided

- Eingabe-ID ist Primärschlüssel und wird in der Anwendung erzeugt; Migration 010 legt für jeden bestehenden Zug eine `done`-Eingabe mit `input_id = turn_id` an.
- `commit_turn` bricht mit Konflikt ab (Rollback), wenn die Eingabe nicht `pending` ist.
- Übergang: `PlayStoryTurn` legt die Eingabe selbst an und setzt sie bei Fehlschlag auf `failed` (Fehlerart des Fehlers, sonst `internal_error`), damit der Run nicht blockiert.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung.
- Überholt: Die Übergangslösung, nach der `PlayStoryTurn` die Eingabe selbst anlegt und auf `failed` setzt, wurde mit `TASK-058` abgelöst.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
