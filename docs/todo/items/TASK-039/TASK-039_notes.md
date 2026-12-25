# TASK-039 — Szenenbild automatisch erzeugen (Policy)

## State

- Goal/Status: Bestandsaufnahme gemacht, Vorschlag liegt beim Owner; nichts umgesetzt. (2026-12-25)
- Next step: Antwort des Owners zum Vorschlag abwarten, dann Ziel und Kriterien anpassen. (2026-12-25)
- Open:
  - Zählweise: x Züge seit dem letzten Bild (Empfehlung) oder feste Züge (5, 10, 15 …) (2026-12-25)
  - Auslöser im Frontend statt nach dem Zug im Backend; die Regel „bei Ortswechsel“ entfällt vorerst (2026-12-25)
- Decided: Keine.
- References: STORY-012, TASK-041

State confirmed after entry 2026-12-25 — Bestandsaufnahme und Vorschlag (6c7c5c3ecc00)

## 2026-12-25 — Bestandsaufnahme und Vorschlag

### Discussed

- Wunsch des Owners: Szenenbilder automatisch erzeugen, in den Admin-Einstellungen ein- und ausschaltbar, per Button oder alle x Züge, lose gekoppelt, Auslöser im Frontend.
- Vorhanden: `POST /runs/{run_id}/scene-images` mit `turn_sequence`, Hintergrund-Erzeugung, Schutz gegen doppelte laufende Bilder je Zug, Anzeige und Abfrage im Play-Screen. Es fehlt eine gespeicherte Admin-Einstellung für den Zeitpunkt; `image_generation_settings` regelt nur, wie ein Bild entsteht, und braucht einen Katalog.
- Auslöser im Frontend: klein, nutzt denselben Aufruf wie der Button, Zug-Workflow bleibt unberührt. Nachteil: kein Bild, wenn die Spielseite beim Zugende geschlossen ist.
- Auslöser im Backend nach dem Zug: unabhängig von der offenen Seite, koppelt aber den Zug-Ablauf an die Bilderzeugung.
- Zählweise „seit dem letzten Bild“: holt verpasste Züge nach, ein Bild per Button zählt mit. Feste Züge: vorhersehbar, verpasste Bilder fallen aus.

### Decided

- Noch nichts.

### Open

- Empfehlung: Auslöser im Frontend, eigene globale Einstellung nach dem Muster des Welt-Trackings (Schalter und Anzahl Züge, Standard aus), Zählung seit dem letzten Bild, Button bleibt. Ein fehlgeschlagenes Bild zählt als Versuch und wird nicht wiederholt.
