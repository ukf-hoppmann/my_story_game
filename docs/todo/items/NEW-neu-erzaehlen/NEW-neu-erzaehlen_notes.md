# NEW-neu-erzaehlen — Ab hier neu erzählen

## State

- Goal/Status: Zurückspulen auf den Stand vor einem Prompt und ab dort neu erzählen; Backlog angelegt, wartet auf `NEW-hintergrundzug`.
- Next step: `NEW-zurueckspulen` nach Abschluss von `NEW-hintergrundzug`.
- Open:
  - Oberfläche zum Ansehen oder Wiederherstellen archivierter Züge ist nicht Teil dieser Story (2026-12-17)
- Decided:
  - Spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Bilder werden archiviert, nicht gelöscht (2026-12-17)
  - Zurückgespulter Stand entsteht als neue Revision (Kopie des alten Snapshots) (2026-12-17)
  - Prompt ist vor dem Neu-Erzählen änderbar; der geänderte ersetzt den alten, der alte wird archiviert (2026-12-17)
  - Unveränderter Prompt wird wieder pending und nicht neu gespeichert (2026-12-17)
  - Zunächst nur im Singleplayer erlaubt (2026-12-17)
  - Name des Buttons: „Ab hier neu erzählen“ (2026-12-17)
- References: `NEW-zurueckspulen`, `NEW-neu-erzaehlen-backend`, `NEW-neu-erzaehlen-frontend`, `NEW-hintergrundzug`, `NEW-regeln-zugsicherung`

State confirmed after entry 2026-12-17 — Zurückspulen und neu erzählen (4692ee04fea8)

## 2026-12-17 — Zurückspulen und neu erzählen

### Discussed

- Der WorldState hat Historie: jede Revision ist ein vollständiger Snapshot, jeder Zug kennt `based_on_revision`.
- Spätere Züge beim Zurückspulen: archivieren (umkehrbar, Architektur-Regel 10) oder löschen.
- Darf der Prompt beim Neu-Erzählen geändert werden?
- Wer darf zurückspulen, da es im Multiplayer alle Spieler trifft?

### Decided

- Archivieren statt löschen.
- Prompt änderbar; der neue tritt an die Stelle des alten, der alte wird archiviert.
- Zunächst nur Singleplayer.
- Revisionen bleiben fortlaufend: Zurückspulen erzeugt eine neue Revision als Kopie.

### Open

- Oberfläche für archivierte Züge: bewusst nicht Teil dieser Story.
