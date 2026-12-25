# TASK-101 — Grundbeschreibung vor Momentaufnahmen schützen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.5). (2026-12-25)
- Next step: Wirkung sowie Dauer und Antwortlänge im Testspiel `TASK-104` ansehen. (2026-12-25)
- Open:
  - Dauer und Antwortlänge nachher sind erst im Testspiel messbar (2026-12-25)
  - Wirkung mit echtem Modell nicht gemessen (2026-12-25)
  - Geänderte Prompts wirken nur nach Import in eine leere Datenbank oder Zurücksetzen (2026-12-25)
- Decided:
  - Zustände einordnen; Anhaltendes bleibt, bis das Modell das Ende meldet (Owner, 2026-12-25)
- References: Spec TASK-101_spec.md; STORY-024, TASK-083, TASK-095, TASK-104

State confirmed after entry 2026-12-25 — Abgeschlossen (f1620f98fa3b)

## 2026-12-25 — Was mit Zuständen passiert

### Discussed

- Wenn die Beschreibung wegfällt, landet Momentanes sonst in den Zuständen, und jedes Update ersetzt heute die ganze Liste. (a) Einordnen und behalten: wie bei Fakten (`TASK-095`); Risiko: Meldet das Modell das Ende nicht, bleibt ein Zustand zu lange. (b) Liste weiter ersetzen: einfacher, verliert aber eine Verletzung, sobald ein Zug sie nicht erwähnt. Empfehlung war (a).

### Decided

- (a) (Owner, 2026-12-25).

### Open

- Freigabe des Plans.

## 2026-12-25 — Plan freigegeben

### Discussed

- Plan für Schritt 2 mit Ergänzung von `story-turn` Regel 4 vorgelegt.

### Decided

- Plan und Regeltext freigegeben; Umsetzung in zwei Sessions nacheinander mit Sonnet, erst `TASK-101`, dann `TASK-102` (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Umsetzung

### Discussed

- Vier Abschnitte, je ein Commit: Vertrag und Antwortschema (5a2d71e), Freigabe (5d95435), Prompts (8e77e20), Doku (7887394).
- Neu: `CandidateConditionLifetime`, Modul `resolve_condition_changes.py`, Codes `momentary_condition` und `condition_unknown`, Ereignis `proposal_item_trimmed`.
- Zustandsnamen dürfen Kommas enthalten; der Ausschnitt der Extraktion trennt sie deshalb mit Semikolon, die Erzählung weiter mit Komma.
- Mit PostgreSQL 16: Backend 1903 bestanden, 10 übersprungen (Live-LM-Studio); Tools 186 bestanden. Frontend unverändert, nicht geprüft.

### Decided

- Auslegungen in der Umsetzung, nicht mit dem Owner besprochen: Momentanes gilt wie nicht genannt (ein beendeter und nur momentan neu genannter Zustand endet). Ein Alias, den die Entität schon trägt, rettet ein sonst leeres Update nicht. Neue Entitäten werden nicht auf doppelte Zustandsnamen geprüft.

### Open

- Siehe Kopf.

## 2026-12-25 — Durchsicht

### Discussed

- Code, Prompts und Doku gegen die Spec durchgesehen; eigener Lauf mit PostgreSQL 16: Backend 1903 bestanden, 10 übersprungen; Tools 186 bestanden.
- Nennt ein Update einen bekannten Zustand ohne Beschreibung, wird die alte Beschreibung gelöscht. Sie soll bleiben; die Korrektur läuft mit `TASK-102`.

### Decided

- Die Auslegungen der Umsetzung passen zur Spec (Momentanes gilt wie nicht genannt; ein bekannter Alias rettet kein leeres Update).

### Open

- Siehe Kopf.

## 2026-12-25 — Abgeschlossen

### Discussed

- Ergebnis und offene Punkte dem Owner vorgelegt.

### Decided

- `TASK-101` und `TASK-102` abgeschlossen, Merge auf `main` (Owner, 2026-12-25).

### Open

- Siehe Kopf.
