# NEW-hauptquest-spielstart — Hauptquest beim Spielstart, Quests je Spiel abschaltbar

## State

- Goal/Status: Umgesetzt und geprüft, wartet auf die Bestätigung des Owners. (2026-12-27)
- Next step: Owner bestätigt; nach `main` erst zusammen mit `NEW-hauptquest-erzaehlung`. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Quests sind je Spiel ein- und ausschaltbar (Owner, 2026-12-27)
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet (Owner, 2026-12-27)
- References: Spec NEW-hauptquest-spielstart_spec.md; STORY-026

State confirmed after entry 2026-12-27 — Umgesetzt und geprüft (84f948d8721f)

## 2026-12-27 — Anlage und Aufteilung

### Discussed

- Der Task ist das erste Stück von `STORY-026`. Backend und Frontend berühren keine gemeinsamen Dateien, wenn die Schnittstelle feststeht. Deshalb steht sie in der Spec, und beide Teile entstehen gleichzeitig.
- Migration 026 ist seit dem 2026-12-26 auf `main` vergeben, die Migration hier heißt 027.
- Die Anweisung für die Quest ist eine eigene Prompt-Aufgabe statt eines Absatzes in `story_initialization`. So fällt sie mit ausgeschalteten Quests ganz weg, und der Admin kann sie einzeln ändern.

### Decided

- Umsetzung in neuen Sessions mit Sonnet (Owner).

### Open

- Nichts.

## 2026-12-27 — Umgesetzt und geprüft

### Discussed

- Geprüfter Stand: 766ae07. Backend mit PostgreSQL 2928 bestanden, 10 übersprungen (brauchen LM Studio), mypy sauber, Tools 187, Vitest 505, `tsc` und oxlint ohne Fehler, GitHub-Lauf „Prüfung“ grün.
- Im Browser gegen das echte Backend mit Datenbank durchgespielt; Sprachmodell und Anmeldung waren nachgebildet: Quest ändern und starten, Zug spielen, Quests im Spiel aus- und wieder einschalten, Start ohne Quests, Antwort ohne Quest, Regie mit zwei Spielerfiguren.
- Fund: Mit ausgeschalteten Quests steht eine gespeicherte Quest noch im Erzähl-Prompt. Die Auswahl der Ziele war hier ausgenommen und gehört zu `NEW-hauptquest-erzaehlung`. Bis dahin verletzt der Branch `llm-integration` §6d.
- Fund: Bei 390 px sind auch die Felder der Hauptquest rechts abgeschnitten. Ursache ist die schon bekannte zu breite Knopfreihe; Behebung vorgeschlagen in `NEW-ziele-seite`.
- Nicht geprüft: die Quest eines echten Modells. Das ist `NEW-hauptquest-testspiel`.

### Decided

- Nichts.

### Open

- Nichts.
