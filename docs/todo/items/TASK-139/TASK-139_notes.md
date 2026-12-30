# TASK-139 — Spielstart nutzt denselben Quest-Ersteller wie das laufende Spiel

## State

- Goal/Status: Abgeschlossen; vom Owner bestätigt, in `main` seit Backend 0.14.1. (2026-12-30)
- Next step: Keiner; der Test mit dem echten Modell läuft über `TASK-138`. (2026-12-30)
- Open:
  - In vorhandenen Datenbanken bleibt der alte Eintrag `main_quest_opening` stehen; er wird nicht benutzt. (2026-12-30)
  - Wurde `main_quest_next` in der Oberfläche selbst geändert, bleibt der eigene Text; er gilt dann auch für die erste Quest. (2026-12-30)
  - Nicht mit einem echten Sprachmodell geprüft. (2026-12-30)
- Decided:
  - Regeländerungen aus der Spec und Umsetzung freigegeben, in neuer Session mit Sonnet (Owner, 2026-12-30)
  - Ein Quest-Ersteller mit eigenem Aufruf für Start und Spiel (Owner, 2026-12-30)
  - Merge nach `main` zusammen mit `TASK-138` (Owner, 2026-12-30)
- References: Spec TASK-139_spec.md; TASK-138, STORY-026, TASK-136

State confirmed after entry 2026-12-30 — Bestätigung (879214b5bac5)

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

## 2026-12-30 — Umsetzung

### Discussed

- `DraftMainQuest` übernimmt zweiten Versuch und Kürzen; Start und Spiel bauen ihn mit derselben Funktion (`_compose_draft_main_quest` in `api/app.py`).
- Das Lesen der Etappen aus der Modellantwort liegt jetzt in `main_quest_wire.py`, weil nur noch dieser Aufruf es braucht.
- Scheitert die Quest am Start, wird das vorhandene Ereignis `main_quest_failed` (`main_quest_next`) protokolliert.
- Die Log-Übersicht nennt den Aufruf am Start „Spielstart: Hauptquest“.
- Geprüft: 3345 Backend-Tests mit PostgreSQL (10 Live-Modell-Tests übersprungen), davon 558 Architekturtests, 220 Tool-Tests, mypy; Spielstart über die API mit nachgebildetem Modell (mit und ohne Quests, zweimal gescheitert, Welt-Tracking aus, ein Aufruf gleichzeitig); Datenbank mit altem Prompt-Eintrag lädt.

### Decided

- Status „Awaiting confirmation“.

### Open

- Siehe Kopf.

## 2026-12-30 — Prüfung und Merge

### Discussed

- Ergebnis in der Planungs-Session geprüft, auch zusammengeführt mit dem neuesten `main`: Code, Regeltexte und Tests passen zur Spec.

### Decided

- Merge nach `main` zusammen mit `TASK-138`, vor dem Test mit dem echten Modell (Owner).

### Open

- Siehe Kopf.

## 2026-12-30 — Bestätigung

### Discussed

- Bericht zur Umsetzung; offen blieb, dass kein echtes Sprachmodell im Einsatz war.

### Decided

- `TASK-139` ist abgeschlossen (Owner).

### Open

- Siehe Kopf.
