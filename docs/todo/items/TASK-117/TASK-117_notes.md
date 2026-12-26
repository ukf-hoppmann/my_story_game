# TASK-117 — Zeitpunkt der Zusammenfassung als eigene Policy

## State

- Goal/Status: Vorgehen vorgelegt, wartet auf den Owner. (2026-12-26)
- Next step: Owner bestätigt das Vorgehen. (2026-12-26)
- Open:
  - Vorgehen aus dem Eintrag „Vorgehen“ (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regel 4, `story-turn` Regel 5; `application/world_tracking/` (Vorbild)

State confirmed after entry 2026-12-26 — Vorgehen (062bd45e58b1)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `play_story_turn.py:236` entscheidet mit `next_sequence % self._summary_interval == 0` selbst, ob zusammengefasst wird, und schneidet das Fenster der Züge gleich mit aus (Zeilen 236 bis 245).
- Regel 4 trennt: Die Policy entscheidet, wann etwas passiert, der Workflow bestimmt die Reihenfolge. Beim Welt-Tracking ist das im selben Ablauf schon so gelöst (`WorldTrackingPolicy`).
- Kleiner Umbau ohne neues Verhalten.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen

### Discussed

- Eine Policy bekommt die Zugnummer und die bisherigen Züge und antwortet entweder „nicht fällig“ oder mit den Zügen, die zusammengefasst werden. `PlayStoryTurn` führt nur noch aus.
- Die erste Fassung macht genau das von heute: alle N Züge. N steht in `Backend/configs/app.toml` (`[story_summary] interval`) und ist dort derzeit 1, also nach jedem Zug.
- Andere Regeln, etwa nach Textlänge oder bei Szenenwechsel, wären danach ein neuer Baustein ohne Änderung am Zug-Ablauf. Sie sind nicht Teil des Tasks.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.
