# TASK-155 — Bibliothek und Spielen

## State

- Goal/Status: 2027-01-02: fertig und geprüft (Typen, Lint, Tests, Bau, Bedienung im Browser gegen das Backend ohne Modell); wartet auf die Prüfung am Gerät.
- Next step: Owner spielt am Handy; danach bestätigen.
- Open: 2027-01-02: Zurück-Taste, Tastatur, Systemleisten und Zoom mit zwei Fingern sind nur am Gerät prüfbar.
- Decided: 2027-01-02: Abweichungen vom Entwurf siehe unten.
- References: `TASK-155_spec.md`, `apk/design/`.

State confirmed after entry 2027-01-02 — Umsetzung (46088d009d29)

## 2027-01-02 — Umsetzung

### Decided

Abweichungen vom Entwurf:

- „Bild-gross“: kein Unterschied im Sichtbaren; für Vorlesehilfen gibt es zusätzlich
  unsichtbare Knöpfe „Ältere/Neuere Version“.
- Die Rückfrage beim Entfernen und die Liste der Vorschläge haben keinen Entwurf;
  sie sind Listen von unten.
- Zwischen zusammengesetzten Abschnitten einer Blase liegt eine Linie mit dem
  Knopf „Abschnitt darüber neu erzählen“, wie auf der Website.
- Bei großer Schrift auf schmalen Geräten wachsen die Namen in der unteren
  Leiste nur so weit, wie sie nebeneinander passen.

### Discussed

Verhalten, das auffallen kann:

- Abmelden, abgelaufene oder ersetzte Anmeldung löschen die ungesendeten Texte,
  auch eine Anmeldung mit Passwort vom Sperrbildschirm aus.
- Beim „Neu erzählen“ wird der Text im Feld nicht gespeichert.
- Nach einem Wechsel der Schriftgröße passt sich die Höhe des Feldes erst beim
  nächsten Buchstaben an.
