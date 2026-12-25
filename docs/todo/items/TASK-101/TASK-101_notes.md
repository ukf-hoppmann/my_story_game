# TASK-101 — Grundbeschreibung vor Momentaufnahmen schützen

## State

- Goal/Status: Spec geschrieben, Plan liegt dem Owner zur Freigabe vor; nichts umgesetzt. (2026-12-25)
- Next step: Freigabe von Plan und Ergänzung von `story-turn` Regel 4. (2026-12-25)
- Open:
  - Dauer und Antwortlänge nachher sind erst im Testspiel messbar (2026-12-25)
- Decided:
  - Zustände einordnen; Anhaltendes bleibt, bis das Modell das Ende meldet (Owner, 2026-12-25)
- References: Spec TASK-101_spec.md; STORY-024, TASK-083, TASK-095, TASK-104

State confirmed after entry 2026-12-25 — Was mit Zuständen passiert (a73b974be42e)

## 2026-12-25 — Was mit Zuständen passiert

### Discussed

- Wenn die Beschreibung wegfällt, landet Momentanes sonst in den Zuständen, und jedes Update ersetzt heute die ganze Liste. (a) Einordnen und behalten: wie bei Fakten (`TASK-095`); Risiko: Meldet das Modell das Ende nicht, bleibt ein Zustand zu lange. (b) Liste weiter ersetzen: einfacher, verliert aber eine Verletzung, sobald ein Zug sie nicht erwähnt. Empfehlung war (a).

### Decided

- (a) (Owner, 2026-12-25).

### Open

- Freigabe des Plans.
