# NEW-hauptquest-spielstart — Hauptquest beim Spielstart, Quests je Spiel abschaltbar

## State

- Goal/Status: Freigegeben und in Arbeit, Backend und Frontend in zwei Sessions. (2026-12-27)
- Next step: Beide Teile prüfen, zusammen testen, dem Owner zeigen. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Quests sind je Spiel ein- und ausschaltbar (Owner, 2026-12-27)
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet (Owner, 2026-12-27)
- References: Spec NEW-hauptquest-spielstart_spec.md; STORY-026

State confirmed after entry 2026-12-27 — Anlage und Aufteilung (4e86ffbf4977)

## 2026-12-27 — Anlage und Aufteilung

### Discussed

- Der Task ist das erste Stück von `STORY-026`. Backend und Frontend berühren keine gemeinsamen Dateien, wenn die Schnittstelle feststeht. Deshalb steht sie in der Spec, und beide Teile entstehen gleichzeitig.
- Migration 026 ist seit dem 2026-12-26 auf `main` vergeben, die Migration hier heißt 027.
- Die Anweisung für die Quest ist eine eigene Prompt-Aufgabe statt eines Absatzes in `story_initialization`. So fällt sie mit ausgeschalteten Quests ganz weg, und der Admin kann sie einzeln ändern.

### Decided

- Umsetzung in neuen Sessions mit Sonnet (Owner).

### Open

- Nichts.
