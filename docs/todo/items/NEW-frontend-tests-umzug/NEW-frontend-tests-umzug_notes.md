# NEW-frontend-tests-umzug — Frontend-Tests nach `Frontend-Web/tests` umziehen

## State

- Goal/Status: Entschieden und beschrieben, noch nicht begonnen. (2026-12-26)
- Next step: Nach `TASK-127` umsetzen, sobald der Owner es freigibt. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Satz zum Ort der Tests in die Architekturregeln (Owner, 2026-12-26)
  - Eigener Task, umgesetzt nach `TASK-127` (Owner, 2026-12-26)
  - Frontend-Tests ziehen nach `Frontend-Web/tests`, `tools/tests` bleibt (Owner, 2026-12-26)
- References: Spec NEW-frontend-tests-umzug_spec.md; TASK-127, TASK-054, TASK-053

State confirmed after entry 2026-12-26 — Anlage (879c5dcc5f7b)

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
