# TASK-139 — Spielstart nutzt denselben Quest-Ersteller wie das laufende Spiel

## State

- Goal/Status: Geplant, Regeländerungen und Umsetzung freigegeben; Spec aktuell. (2026-12-30)
- Next step: Umsetzung in neuer Session mit Sonnet, sobald `TASK-138` fertig ist. (2026-12-30)
- Open: Nichts. (2026-12-30)
- Decided:
  - Regeländerungen aus der Spec und Umsetzung freigegeben, in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Ein Quest-Ersteller mit eigenem Aufruf für Start und Spiel (Owner, 2026-12-30)
- References: Spec TASK-139_spec.md; TASK-138, STORY-026, TASK-136

State confirmed after entry 2026-12-30 — Freigabe (8855cc445653)

## 2026-12-30 — Anlage und Planung

### Discussed

- Der Owner stellt sich den Quest-Ersteller als eigenen Aufruf vor, der auf der letzten Quest aufbaut und überall wiederverwendbar ist. Codebefund: Im Spiel ist es so (`DeriveMainQuest`), am Start kommt die Quest mit der Eröffnung.
- Der Weg am Start wurde in `STORY-026` gewählt, weil Eröffnung und Quest dann zusammenpassen und kein weiterer Aufruf nötig ist. Dagegen steht jetzt: Der eigene Aufruf existiert, und er kann gleichzeitig mit der Extraktion laufen.
- Abhängigkeit: Der gemeinsame Aufruf-Pool am Start entsteht in `TASK-138`.

### Decided

- Task anlegen und planen (Owner). Ersetzt für den Start die Wahl aus `STORY-026`.

### Open

- Regeltexte, siehe Spec.

## 2026-12-30 — Freigabe

### Discussed

- Open from 2026-12-30 (Freigabe der Regeltexte) resolved: Der Owner hat sie freigegeben.

### Decided

- Regeländerungen wie in der Spec; Umsetzung je Task in einer neuen Session mit Sonnet, `TASK-138` zuerst (Owner).

### Open

- Nichts.
