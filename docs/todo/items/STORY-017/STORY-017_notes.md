# STORY-017 — Ab hier neu erzählen

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt; Backend, API und Frontend sind umgesetzt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open:
  - Browser-Check mit echtem Backend steht aus (`TASK-062`) (2026-12-17)
  - Archivierte Züge lassen sich nicht ansehen oder wiederherstellen; das war nicht Teil der Story. Für Szenenbilder plant das `TASK-063` (2026-12-25)
- Decided:
  - Spätere Züge, Eingaben, Zusammenfassungs-Abschnitte und Bilder werden archiviert, nicht gelöscht (2026-12-17)
  - Zurückgespulter Stand entsteht als neue Revision (Kopie des alten Snapshots) (2026-12-17)
  - Prompt ist vor dem Neu-Erzählen änderbar; der geänderte ersetzt den alten, der alte wird archiviert (2026-12-17)
  - Unveränderter Prompt wird wieder pending und nicht neu gespeichert (2026-12-17)
  - Zunächst nur im Singleplayer erlaubt (2026-12-17)
  - Name des Buttons: „Ab hier neu erzählen“ (2026-12-17)
  - Icon-Button nur bei genau einem Mitglied und ohne laufende Eingabe; er übernimmt den alten Prompt in das Eingabefeld, einen Dialog gibt es nicht (2026-12-25)
  - Zurückspulen leert die gespeicherten Fortsetzungsvorschläge (`TASK-073`) (2026-12-25)
- References: `TASK-060`, `TASK-061`, `TASK-062`, `STORY-016`, `TASK-056`, `TASK-063`, `TASK-073`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (83576038fdb5)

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

## 2026-12-17 — Frontend umgesetzt

### Decided

- `TASK-062` setzt Button und Dialog um (Details in dessen Notizen); damit sind alle Pflicht-Kinder mindestens `Awaiting confirmation`, die Story steht auf `Awaiting confirmation`.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf nannte die Story noch als unbestätigt und einen Dialog. Der Dialog wurde noch am 2026-12-17 durch einen Icon-Button ersetzt (eb65f70).
- Eine Zeile unter „Decided“ stand außerhalb der Liste.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
