# NEW-zustaende-vergleichen — Zustände nicht doppelt und nicht als Alias

## State

- Goal/Status: Geplant, noch nicht freigegeben. (2026-12-25)
- Next step: Owner gibt Plan und Regeltext frei, dann Umsetzung. (2026-12-25)
- Open:
  - Regeltext für `story-turn` Regel 4, siehe Spec (Vorschlag, 2026-12-25)
  - Griffe und Haltungen gelten oft als anhaltend (13 von 45 Zuständen); erst nach dem nächsten Testspiel entscheiden (2026-12-25)
- Decided:
  - Task unter `STORY-024` anlegen und planen (Owner, 2026-12-25)
- References: Spec NEW-zustaende-vergleichen_spec.md; STORY-024, TASK-104 (Vorschlag V4), TASK-101

State confirmed after entry 2026-12-25 — Anlage aus dem ersten Testspiel (79579acd67c3)

## 2026-12-25 — Anlage aus dem ersten Testspiel

### Discussed

- Befund (`TASK-104`): Am Spielende stand zweimal derselbe Zustand doppelt da, einmal ohne und einmal mit Zusatz in Klammern. Ein Zustand stand als Alias in der Namensliste eines Gegenstands.
- Kernfrage 1: Klammerzusatz beim Vergleich immer weglassen? Empfehlung: nur, wenn einer von beiden keinen Zusatz hat. Sonst würden „gebrochener Arm (links)“ und „gebrochener Arm (rechts)“ zu einem Zustand.
- Kernfrage 2: Auch „Name (Zusatz)“ nicht mehr als Alias speichern, wie in V4 vorgeschlagen? Verworfen: Solche Aliase entstehen bei richtigen Umleitungen und sorgen dafür, dass derselbe Name im nächsten Zug sofort erkannt wird.
- Zusammengesetzte Gesten aus V4 stehen in `NEW-gegenstaende-einordnen`.

### Decided

- Der Owner hat Anlegen und Planen beauftragt (2026-12-25).

### Open

- Siehe Kopf.
