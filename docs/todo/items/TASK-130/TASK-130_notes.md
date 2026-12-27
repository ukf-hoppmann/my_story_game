# TASK-130 — Hauptquest beim Spielstart, Quests je Spiel abschaltbar

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. (2026-12-27)
- Next step: Keiner. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-27)
  - Schon jetzt nach `main`, vor den übrigen Tasks (Owner, 2026-12-27)
  - Quests sind je Spiel ein- und ausschaltbar (Owner, 2026-12-27)
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet (Owner, 2026-12-27)
- References: Spec TASK-130_spec.md; STORY-026

State confirmed after entry 2026-12-27 — Bestätigt (68af9dea24df)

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
- Fund: Mit ausgeschalteten Quests steht eine gespeicherte Quest noch im Erzähl-Prompt. Die Auswahl der Ziele war hier ausgenommen und gehört zu `TASK-131`. Bis dahin verletzt der Branch `llm-integration` §6d.
- Fund: Bei 390 px sind auch die Felder der Hauptquest rechts abgeschnitten. Ursache ist die schon bekannte zu breite Knopfreihe; Behebung vorgeschlagen in `TASK-133`.
- Nicht geprüft: die Quest eines echten Modells. Das ist `TASK-134`.

### Decided

- Nichts.

### Open

- Nichts.

## 2026-12-27 — In main

### Discussed

- Empfohlen war, erst zusammen mit `TASK-131` nach `main` zu gehen, weil eine gespeicherte Quest auch mit ausgeschalteten Quests im Erzähl-Prompt steht. Betroffen sind nur Spiele, in denen Quests nachträglich ausgeschaltet werden.

### Decided

- Der Owner möchte schon jetzt mergen, um seinen Stand zu synchronisieren (Owner).

### Open

- Nichts.

## 2026-12-27 — Bestätigt

### Decided

- Der Task ist abgeschlossen (Owner). Funde aus dem Spiel mit echtem Modell gehören zu `TASK-134`.
