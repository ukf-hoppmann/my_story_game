# TASK-132 — Ende der Hauptquest erkennen und die nächste ableiten

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. (2026-12-27)
- Next step: Keiner. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-27)
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet; nach `main`, sobald alles getestet ist (Owner, 2026-12-27)
- References: Spec TASK-132_spec.md; STORY-026, TASK-134

State confirmed after entry 2026-12-27 — Bestätigt (0a11c67c799e)

## 2026-12-27 — Umsetzung und Prüfung

### Discussed

- Der Aufruf zur Hauptquest steht in der Warteschlange hinter Extraktion und Zusammenfassung. Bei fünf Aufrufen wartet er als letzter.
- Ein Spiel ohne Eröffnung schickt beim Ableiten keinen Initialprompt mit; der Aufruf scheitert daran nicht. In der Regie ohne Spielerfigur entfällt die Liste der Figuren.
- Geprüft mit echtem Backend und nachgebildetem Modell: offen, erledigt, gescheitert, ohne Beleg, beide Aufrufe zweimal gescheitert, Spiel ohne Hauptquest begonnen, „Ab hier neu erzählen“ über das Ende hinweg, ohne Quests und ohne Welt-Tracking.

### Decided

- Umsetzung freigegeben, in neuen Sessions mit Sonnet; nach `main`, sobald alles getestet ist (Owner).

### Open

- Nichts.

## 2026-12-27 — Bestätigt

### Decided

- Der Task ist abgeschlossen (Owner). Funde aus dem Spiel mit echtem Modell gehören zu `TASK-134`.
