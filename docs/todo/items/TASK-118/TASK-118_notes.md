# TASK-118 — Architekturtests auf die Bauregeln ausweiten

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - `architecture.md` nennt bei den Regeln 2, 3 und 12 den Test (Owner, 2026-12-26)
  - Vier neue Architekturtests (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-118_spec.md; `Backend/tests/architecture/`, `docs/development/architecture.md` Regeln 2, 3 und 6; TASK-053 (verschiebt den Testordner)

State confirmed after entry 2026-12-26 — Abschluss (21fe7613344b)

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

## 2026-12-26 — Umsetzung

### Discussed

- Neu in `Backend/tests/architecture/`: `test_operation_contract.py` (Regel 2), `test_operation_construction.py` (Regeln 2 und 4), `test_run_access.py` (Regel 12); `test_dependencies.py` verbietet Infrastruktur → API. Gemeinsame AST-Helfer in `Backend/tests/helpers/`; alle Importprüfungen lösen relative Importe auf.
- Operation ist eine öffentliche Klasse der Anwendungsschicht (kein `Protocol`) mit `apply`, oder mit Methoden und einer Anfrage `<Name>Request`. So fällt auch eine Operation mit umbenanntem `apply` auf. Geprüft: 96 Operationen, davon 18 mit Lauf-Bezug; der Abgleich mit dem Katalog zeigt keine Lücke.
- Als Lauf-Bezug zählt ein Feld `run_id` oder `…_run_id` (also auch `source_run_id` von `StartPlaythrough`).
- Einzige Ausnahme von Regel 12: `CommitCompletedTurn` (läuft nur in `PlayStoryTurn` nach dessen Prüfung). `ExecuteStoryTurn` braucht keinen Eintrag: Der Test sieht die Prüfung über `PlayStoryTurn`.
- Grenze des Tests zu Regel 12: Er prüft, dass die Prüfung benutzt wird, nicht, dass ihr Ergebnis beachtet wird; das sichern die Verhaltenstests.
- Verstöße im heutigen Code: keine. Jeder Test ist an Beispielen mit Verstoß geprüft (stehen als Testfälle daneben).
- Ergebnis (mit `TASK-117` und `TASK-119`): Backend 2743 bestanden, 10 übersprungen (LM Studio); Tools 187 bestanden. Mit dem Code aus `TASK-117` sind es 98 Operationen.

### Decided

- Nichts Neues.

### Open

- Nichts.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-118` ist abgeschlossen (Owner).

### Open

- Nichts.
