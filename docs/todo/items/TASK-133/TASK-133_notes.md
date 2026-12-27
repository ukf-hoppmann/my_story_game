# TASK-133 — Seite „Ziele“ mit Prüfen, Aufgeben und Wieder öffnen

## State

- Goal/Status: Umgesetzt und geprüft, wartet auf die Bestätigung des Owners. (2026-12-27)
- Next step: Owner bestätigt; mit echtem Modell zeigt es das Testspiel `TASK-134`. (2026-12-27)
- Open: Nichts. (2026-12-27)
- Decided:
  - Umsetzung freigegeben, in neuen Sessions mit Sonnet; nach `main`, sobald alles getestet ist (Owner, 2026-12-27)
- References: Spec TASK-133_spec.md; STORY-026, TASK-134

State confirmed after entry 2026-12-27 — Umsetzung und Prüfung (f555879fb362)

## 2026-12-27 — Umsetzung und Prüfung

### Discussed

- „Aufgeben“ fragt vorher nach. Das Ergebnis des Prüfens steht unter der Quest und verschwindet mit dem nächsten Zug; eine Fehlermeldung jetzt auch.
- „Noch mal prüfen“ leitet keine nächste Quest ab, das macht der nächste Zug. Ändert sich der Spielstand während des Prüfens, wird nichts gespeichert.
- Beginnt und endet eine Quest im selben Zug, steht dort „Zug 2“ statt „Zug 2 bis 2“.
- Geprüft im Browser mit echtem Backend und nachgebildetem Modell, auch bei 390 px: alle Aktionen, Sperre im laufenden Zug, Modellfehler, Quests aus. Der letzte Schritt des Wizards ist dort nicht mehr abgeschnitten.

### Decided

- Umsetzung freigegeben, in neuen Sessions mit Sonnet; nach `main`, sobald alles getestet ist (Owner).

### Open

- Nichts.
