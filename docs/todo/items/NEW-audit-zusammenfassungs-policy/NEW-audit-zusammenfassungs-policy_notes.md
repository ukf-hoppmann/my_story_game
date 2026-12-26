# NEW-audit-zusammenfassungs-policy — Zeitpunkt der Zusammenfassung als eigene Policy

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Plan vorlegen und Freigabe einholen. (2026-12-26)
- Open: nichts
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regel 4, `story-turn` Regel 5; `application/world_tracking/` (Vorbild)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (9eb187dfc8fc)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- `play_story_turn.py:236` entscheidet mit `next_sequence % self._summary_interval == 0` selbst, ob zusammengefasst wird, und schneidet das Fenster der Züge gleich mit aus (Zeilen 236 bis 245).
- Regel 4 trennt: Die Policy entscheidet, wann etwas passiert, der Workflow bestimmt die Reihenfolge. Beim Welt-Tracking ist das im selben Ablauf schon so gelöst (`WorldTrackingPolicy`).
- Kleiner Umbau ohne neues Verhalten.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.
