# NEW-frontend-tests-umzug — Frontend-Tests nach `Frontend-Web/tests` umziehen

## State

- Goal/Status: Freigegeben und in Arbeit. (2026-12-26)
- Next step: Eine Session setzt um, danach Prüfung und Freigabe für `main`. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Umsetzung freigegeben, in einer neuen Session mit Sonnet (Owner, 2026-12-26)
  - Satz zum Ort der Tests in die Architekturregeln (Owner, 2026-12-26)
  - Eigener Task, umgesetzt nach `TASK-127` (Owner, 2026-12-26)
  - Frontend-Tests ziehen nach `Frontend-Web/tests`, `tools/tests` bleibt (Owner, 2026-12-26)
- References: Spec NEW-frontend-tests-umzug_spec.md; TASK-127, TASK-054, TASK-053

State confirmed after entry 2026-12-26 — Freigabe (b057922f9012)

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
