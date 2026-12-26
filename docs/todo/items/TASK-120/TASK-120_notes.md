# TASK-120 — Automatische Prüfung bei jedem Push einrichten

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit 2026-12-26. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts für diesen Task; gesammelt in STORY-025: Node-Version im README. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - GitHub prüft bei jedem Push, meldet nur (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-120_spec.md; `.github/workflows/pruefung.yml`; `README.md` (Tests)

State confirmed after entry 2026-12-26 — Abschluss (c6c612f2813d)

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

## 2026-12-26 — Umsetzung

### Discussed

- `.github/workflows/pruefung.yml`: drei parallele Jobs, nur Leserechte, Actions auf Commits festgelegt, Datenbank ohne Passwort.
- Übersprungene Tests: Der Job ist rot, sobald im Backend ein anderer Test als die 10 Live-Tests übersprungen wird.
- Vorab hier in frischem Klon mit neuen Umgebungen: alle drei Jobs grün; ohne Datenbank rot (123 Tests unerwartet übersprungen).
- Erster Lauf auf GitHub (Commit `07a721c`) grün: https://github.com/ukf-hoppmann/my_story_game/actions/runs/51947234467 — Backend 2749 bestanden, 10 übersprungen, Tools 187, Vitest 425, mypy ohne Meldung. Dauer: Backend 69 s, Typprüfung 19 s, Frontend 43 s.
- Zu Kriterium 4: Der rote Fall ist nur hier gezeigt (Rückgabewert 1). Auf GitHub wurde kein absichtlich roter Stand gepusht, weil andere Sitzungen auf demselben Branch arbeiten.
- Node: Der Lauf nutzt Node 22, Python 3.13. Hier liefen die Vitest-Tests auch mit Node 20.20, die Pakete nennen es aber nicht als unterstützt.

### Decided

- Nichts Neues.

### Open

- Siehe Kopf.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-120` ist abgeschlossen (Owner).

### Open

- Nichts für diesen Task. In den Notizen von `STORY-025` gesammelt: Node-Version im README.
