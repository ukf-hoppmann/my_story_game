# TASK-039 — Szenenbild automatisch erzeugen (Policy)

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt; in `main` seit Backend 0.6.6 und Frontend 0.6.3. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open: Keine; der Lauf gegen echtes Modal gehört zu `TASK-041`. (2026-12-25)
- Decided:
  - Gezählt wird ab dem letzten Bild; Bilder per Button und fehlgeschlagene Bilder zählen mit. (2026-12-25)
  - Der Auslöser sitzt im Frontend; die Regel „bei Ortswechsel“ entfällt vorerst. (2026-12-25)
- References: STORY-012, TASK-041, `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Abschluss (08e2e42871e0)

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

## 2026-12-25 — Entscheidung und Umsetzung

### Decided

- Der Owner hat den Vorschlag freigegeben: „Los, ab letztem Bild“. Damit gilt: Zählung ab dem letzten Bild, Auslöser im Frontend, eigene globale Einstellung (Standard aus, 5 Züge), Button bleibt, „bei Ortswechsel“ entfällt vorerst.

### Implemented

- Backend: eigenes Paket `scene_image_automation` mit Tabelle `scene_image_automation_setting` (Migration `020`), Endpunkten für Admin und Spieler. Die Bilderzeugung und der Zug-Ablauf sind unverändert.
- Frontend: Abschnitt „Automatische Szenenbilder“ im Tab „Bilder“; `useAutoSceneImage` prüft nach jedem fertigen Zug Regel und Bilderliste frisch und stellt dieselbe Anfrage wie der Button.
- Ein Bild im Papierkorb zählt nicht mit, weil die Bilderliste es nicht enthält.

### Verified

- Alle Testsuiten von Backend (mit PostgreSQL), Werkzeugen und Frontend.
- Ablauf im Browser mit echtem Backend und PostgreSQL, aber lokalen Ersatzdiensten für LLM, Modal und Login. Abstand 2: Bild nach Zug 2, Bild per Button zu Zug 3 zählt mit, nächstes nach Zug 5; aus: keine Bilder; neu laden allein: kein Bild; wieder an: Bild nach Zug 8.

## 2026-12-25 — Merge nach main

### Decided

- Der Owner hat den Merge nach `main` freigegeben.

### Implemented

- Merge `3628dee`, Release Backend 0.6.6 (`63693a0`) und Frontend 0.6.3 (`919e227`). Alle Testsuiten liefen vorher auf dem mit 0.6.5 zusammengeführten Stand.

## 2026-12-25 — Abschluss

### Decided

- Der Owner hat `TASK-039` als abgeschlossen bestätigt. Gegen echtes Modal oder ein echtes LLM ist die Automatik nicht gelaufen; das prüft `TASK-041`.
