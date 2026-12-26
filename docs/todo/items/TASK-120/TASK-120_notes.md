# TASK-120 — Automatische Prüfung bei jedem Push einrichten

## State

- Goal/Status: Vorgehen vom Owner bestätigt, nicht begonnen. (2026-12-26)
- Next step: Umsetzen, sobald alle Tasks der Story besprochen sind. (2026-12-26)
- Open: nichts
- Decided:
  - GitHub prüft bei jedem Push, meldet nur (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-120_spec.md; `README.md`, `docs/techdocs/operations.md`; `TASK-119` (kommt später dazu)

State confirmed after entry 2026-12-26 — Bestätigt (4862f8e1b80d)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Im Repository gibt es keine Konfiguration für automatische Prüfungen (kein `.github`). Architektur-, Persistenz- und Frontend-Tests greifen nur, wenn sie jemand startet.
- Ohne `STORY_GAME_POSTGRES_DSN` werden 122 Tests übersprungen und der Lauf ist trotzdem grün. 112 davon brauchen nur eine Datenbank; die übrigen 10 sind Live-Tests gegen LM Studio.
- Dauer im Audit: Backend mit PostgreSQL rund 30 Sekunden, Frontend rund 20 Sekunden (ohne Installation).
- Die Typprüfung des Backends kommt dazu, sobald `TASK-119` fertig ist; dieser Task wartet nicht darauf.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Vorgehen

### Discussed

- Vorschlag: GitHub Actions bei jedem Push auf `main` und `claude/*`. Drei parallele Prüfungen: Backend-Tests mit PostgreSQL, Typprüfung Backend, Frontend (Typen, Lint, Tests).
- Kosten: Das Repository ist öffentlich; dort sind die Standard-Rechner von GitHub Actions kostenlos.
- Live-Tests gegen LM Studio und Modal laufen nicht mit.
- Die Prüfung meldet nur; sie sperrt nichts. Eine Sperre für `main` wäre eine Einstellung auf GitHub, die der Owner setzt.
- Risiko: Dateien unter `.github/workflows` darf eine Cloud-Sitzung nur pushen, wenn die Claude-App auf GitHub dieses Recht hat. Falls nicht, muss der Owner die Datei selbst pushen oder das Recht geben.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Umfang und Kosten vorgestellt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.
