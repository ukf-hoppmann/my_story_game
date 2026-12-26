# NEW-audit-architekturtests — Architekturtests auf die Bauregeln ausweiten

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Nach `NEW-audit-verdrahtung` planen. (2026-12-26)
- Open:
  - `GenerateSceneImage` nimmt `SceneImageJob` statt einer `…Request`: umbenennen oder als Ausnahme zulassen (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `Backend/tests/architecture/`, `docs/development/architecture.md` Regeln 2, 3 und 6; TASK-053 (verschiebt den Testordner)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (fd3e39c2d7b3)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `Backend/tests/architecture/` prüft nur Importe von Domain, Anwendung, API und Utils. Die Regeln 2 (Vertrag der Operationen) und 4 (Verdrahtung) prüft niemand automatisch.
- Heute ist der Stand gut: Alle 90 Operationen haben `apply` mit typisiertem Ergebnis. Die einzige Abweichung ist der Name der Anfrage bei `GenerateSceneImage`.
- Zwei Lücken in der Importprüfung, beide derzeit ohne Verstoß: Importe von der Infrastruktur zur API sind nicht verboten, und relative Importe (`from ..x import y`) werden übersehen, weil nur nach `story_game…` gesucht wird.
- Die Prüfungen aus dem Audit waren kleine Skripte über den Syntaxbaum. Sie lassen sich als Tests übernehmen.
- Setzt `NEW-audit-verdrahtung` voraus, sonst ist der Test „erzeugt keine andere Operation“ von Anfang an rot.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
