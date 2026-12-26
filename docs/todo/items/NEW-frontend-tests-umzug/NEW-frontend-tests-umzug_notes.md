# NEW-frontend-tests-umzug — Frontend-Tests nach `Frontend-Web/tests` umziehen

## State

- Goal/Status: Abgeschlossen, auf `main`. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Auf `main` bringen und abschließen (Owner, 2026-12-26)
  - Umsetzung freigegeben, in einer neuen Session mit Sonnet (Owner, 2026-12-26)
  - Satz zum Ort der Tests in die Architekturregeln (Owner, 2026-12-26)
  - Eigener Task, umgesetzt nach `TASK-127` (Owner, 2026-12-26)
  - Frontend-Tests ziehen nach `Frontend-Web/tests`, `tools/tests` bleibt (Owner, 2026-12-26)
- References: Spec NEW-frontend-tests-umzug_spec.md; TASK-127, TASK-054, TASK-053

State confirmed after entry 2026-12-26 — Abschluss (6b4ebdf95493)

## 2026-12-26 — Anlage

### Discussed

- Herkunft: Punkt 10 in `TASK-127`, davor `TASK-054`. Die Testregel des Harness verlangt einen Testordner statt Tests neben dem Code; Abweichungen entscheidet der Owner.
- Empfohlen war, die Tests neben dem Code zu lassen: bei Vitest üblich, kein Umbau. Der Owner möchte sie umziehen.
- Eigener Task statt Teil von `TASK-127`: Verschobene und geänderte Tests blieben sonst schwer zu unterscheiden.
- Kein Parent, wie beim gleichen Umzug im Backend (`TASK-053`).

### Decided

- Umzug nach `Frontend-Web/tests`; `tools/tests` bleibt (Owner).
- Eigener Task nach `TASK-127` (Owner).
- Der Satz aus der Spec kommt in Abschnitt 6 der Architekturregeln (Owner).

### Open

- Nichts.

## 2026-12-26 — Freigabe

### Discussed

- Seit der Spec ist Frontend 0.7.11 dazugekommen: jetzt 62 Testdateien und 472 Tests.
- Tests, die später noch unter `src` angelegt werden, sollen weiter laufen und nicht still wegfallen. Deshalb schränkt der Umzug das Suchmuster von Vitest nicht auf `tests` ein.

### Decided

- Umsetzung in einer neuen Session mit Sonnet (Owner).

### Open

- Nichts.

## 2026-12-26 — Umsetzung und Prüfung

### Discussed

- Umzug in 49026d2, Regeln und Anleitung in 6230368. `integration` hat 8 Dateien (App, Routen und die ganzen Seiten Landing, Library, Play mit StorySettings, Settings, Wizard), `unit` die übrigen 54. Maßstab: Rendert der Test die ganze App oder eine ganze Seite, ist er `integration`.
- Geprüft: 62 Dateien und 472 Tests vorher und nachher mit denselben Namen, alle grün. In den Tests änderten sich nur Pfade. Typprüfung, Lint und Build ohne Fehler, Lauf auf GitHub grün.
- Die Prüfungen greifen auch am neuen Ort: Ein falscher Import, ein Typfehler und ein Lint-Fehler wurden absichtlich eingebaut, gemeldet und zurückgenommen.
- Nicht geprüft: Start mit Docker Compose. Unter `src` hat sich außer dem Verschieben nichts geändert.
- Gemeldet, nicht geändert: Der Scope `frontend` nennt nur `Frontend-Web/src/**`. Das ist wie beim Backend, dessen Scopes die Tests auch nicht nennen. In `.claude-harness/config.toml` steht als Testordner nur `Backend/tests`.

### Decided

- Nichts Neues.

### Open

- Freigabe für `main`.

## 2026-12-26 — Abschluss

### Decided

- Auf `main` bringen (Merge 89a9a76) und als erledigt abschließen (Owner).

### Open

- Nichts.
