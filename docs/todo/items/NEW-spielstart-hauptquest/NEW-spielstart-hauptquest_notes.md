# NEW-spielstart-hauptquest — Spielstart nutzt denselben Quest-Ersteller wie das laufende Spiel

## State

- Goal/Status: Geplant, noch nicht begonnen; Spec aktuell. (2026-12-30)
- Next step: Regeländerungen und Umsetzung durch den Owner freigeben lassen, nach `NEW-spielstart-extraktion`. (2026-12-30)
- Open:
  - Freigabe der Regeländerungen aus der Spec (2026-12-30)
- Decided:
  - Ein Quest-Ersteller mit eigenem Aufruf für Start und Spiel (Owner, 2026-12-30)
- References: Spec NEW-spielstart-hauptquest_spec.md; NEW-spielstart-extraktion, STORY-026, TASK-136

State confirmed after entry 2026-12-30 — Anlage und Planung (de8f2d45495b)

## 2026-12-30 — Anlage und Planung

### Discussed

- Der Owner stellt sich den Quest-Ersteller als eigenen Aufruf vor, der auf der letzten Quest aufbaut und überall wiederverwendbar ist. Codebefund: Im Spiel ist es so (`DeriveMainQuest`), am Start kommt die Quest mit der Eröffnung.
- Der Weg am Start wurde in `STORY-026` gewählt, weil Eröffnung und Quest dann zusammenpassen und kein weiterer Aufruf nötig ist. Dagegen steht jetzt: Der eigene Aufruf existiert, und er kann gleichzeitig mit der Extraktion laufen.
- Abhängigkeit: Der gemeinsame Aufruf-Pool am Start entsteht in `NEW-spielstart-extraktion`.

### Decided

- Task anlegen und planen (Owner). Ersetzt für den Start die Wahl aus `STORY-026`.

### Open

- Regeltexte, siehe Spec.
