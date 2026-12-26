# TASK-118 — Architekturtests auf die Bauregeln ausweiten

## State

- Goal/Status: Vorgehen vom Owner bestätigt, Umsetzung steht an. (2026-12-26)
- Next step: Umsetzen. (2026-12-26)
- Open: nichts
- Decided:
  - `architecture.md` nennt bei den Regeln 2, 3 und 12 den Test (Owner, 2026-12-26)
  - Vier neue Architekturtests (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-118_spec.md; `Backend/tests/architecture/`, `docs/development/architecture.md` Regeln 2, 3 und 6; TASK-053 (verschiebt den Testordner)

State confirmed after entry 2026-12-26 — Testverweise freigegeben (c8e4c7c560b6)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `Backend/tests/architecture/` prüft nur Importe von Domain, Anwendung, API und Utils. Die Regeln 2 (Vertrag der Operationen) und 4 (Verdrahtung) prüft niemand automatisch.
- Heute ist der Stand gut: Alle 90 Operationen haben `apply` mit typisiertem Ergebnis. Die einzige Abweichung ist der Name der Anfrage bei `GenerateSceneImage`.
- Zwei Lücken in der Importprüfung, beide derzeit ohne Verstoß: Importe von der Infrastruktur zur API sind nicht verboten, und relative Importe (`from ..x import y`) werden übersehen, weil nur nach `story_game…` gesucht wird.
- Die Prüfungen aus dem Audit waren kleine Skripte über den Syntaxbaum. Sie lassen sich als Tests übernehmen.
- Setzt `TASK-116` voraus, sonst ist der Test „erzeugt keine andere Operation“ von Anfang an rot.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Vorgehen

### Discussed

- Neue Architekturtests:
  1. Jede Operation hat `apply` mit genau einer typisierten Anfrage und einem typisierten Ergebnis.
  2. Keine Operation erzeugt eine andere (sichert `TASK-116`).
  3. Anfragen mit `run_id` enthalten die Identität des Aufrufers; Ausnahmen stehen in einer begründeten Liste (sichert `TASK-115`).
  4. Infrastruktur importiert nichts aus der API; relative Importe über Schichtgrenzen werden erkannt.
- Der Scope-Test entsteht mit `TASK-113`.
- Der offene Punkt zu `GenerateSceneImage` entfällt: Der Test verlangt eine typisierte Anfrage, keinen bestimmten Namen.
- In `architecture.md` bekommen die Regeln 2, 3 und 12 nur den Verweis auf ihren Test (`Enforced by`), der Wortlaut bleibt.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Inhalt der Tests vorgestellt. Der Verweis auf die Tests in `architecture.md` kam dabei nicht zur Sprache und wird nachgefragt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Siehe Kopf.

## 2026-12-26 — Testverweise freigegeben

### Discussed

- `architecture.md` darf bei den Regeln 2, 3 und 12 den zugehörigen Test nennen; der Wortlaut bleibt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.
