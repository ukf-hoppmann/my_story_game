# TASK-073 — Fortsetzungsvorschläge des letzten Zugs persistieren

## State

- Goal/Status: Fortsetzungsvorschläge sollen ein Neuladen überleben; Entwurf entschieden, Spec aktuell, Plan folgt (2026-12-18).
- Next step: Plan vorlegen und Freigabe zur Umsetzung abwarten (2026-12-18).
- Open:
  - Ob der Wortlaut von `llm-integration.md` §5/§5a wie vorgeschlagen ergänzt wird, ist freigegeben; die Ergänzung selbst ist Teil der Umsetzung (2026-12-18).
- Decided:
  - Ablage als Spalte am Run (`game_runs`), nicht an der Spielereingabe; nur der letzte Satz zählt (2026-12-18).
  - Nach „Ab hier neu erzählen“ (Zurückspulen) werden die Vorschläge geleert (2026-12-18).
  - `llm-integration.md` §5/§5a wird ergänzt: nicht kanonisch, einmal je Run gehalten, jederzeit ersetzbar (2026-12-18).
- References: Spec TASK-073_spec.md; TASK-033, TASK-034, STORY-017

State confirmed after entry 2026-12-18 — Ablage, Zurückspulen und Architektur (21240db2349f)

## 2026-12-18 — Ablage, Zurückspulen und Architektur

### Discussed

- Befund: Vorschläge der Eröffnung leben nur im Wizard-Cache (verworfen beim Bestätigen), die regulärer Züge nur in `BackgroundTurnRunner._results` (max. 200, weg beim Neustart). `Play.tsx` hält sie lokal; nach dem Neuladen gibt es keine Quelle.
- Ablage: (a) Spalte am Run — ein Ort, wird im selben Commit wie der Zug geschrieben; (b) an der Spielereingabe plus Run für die Eröffnung — hält einen Verlauf je Zug, aber ohne erkennbaren Nutzen und mit mehr Aufwand.
- Nach dem Zurückspulen: leeren (die alten passen nicht zum zurückgespulten Stand) oder den Zug neu erzählen lassen (geschieht ohnehin).
- Architektur: §5/§5a verbietet nur die Speicherung als Teil von `GameState`/`StoryTurn`; eine eigene Ablage daneben widerspricht dem Wortlaut nicht, das Wort „transient“ passt aber nicht mehr.

### Decided

- Spalte am Run (a), Begründung: einfach, atomar mit dem Zug.
- Nach dem Zurückspulen leer; der neu erzählte Zug setzt sie neu.
- §5/§5a wird ergänzt (Regel 8 freigegeben vom Owner).

### Open

- Keine.
