# TASK-098 — Namenssperre in der Freigabe und Aliase nur ergänzen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt, in `main` (Backend 0.6.4). (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open:
  - Ein blankes `pytest` in `Backend` bricht in dieser Cloud-Umgebung beim Sammeln ab, `python -m pytest` läuft (2026-12-25)
- Decided:
  - Verbrauchter und gleichnamiger neuer Gegenstand: der neue wird angelegt (Owner, 2026-12-25; mit `TASK-102`, ersetzt „Umleitung bleibt“)
  - Gegenstand: Umgeleitet wird auf den ersten gleichnamigen, dessen Besitzer passt, nicht nur auf den ersten in Weltreihenfolge (2026-12-25)
  - Macht erst die Umleitung zwei Beziehungen gleich, bleibt die erste; ein umgeleiteter Ort steht einmal in der Szene (2026-12-25)
- References: Spec TASK-098_spec.md; STORY-024, TASK-099, TASK-100

State confirmed after entry 2026-12-26 — Abgeschlossen (b2262c7ce2c9)

## 2026-12-25 — Umsetzung

### Discussed

- Erkennen liegt in `redirect_duplicate_entities.py`, `ApproveWorldChanges` ruft es auf und wertet das Ergebnis aus.
- „Szene und Beziehungen brauchen keinen Sonderfall“ (Spec) galt nicht ganz: Zwei gleiche Beziehungen desselben Vorschlags wären beide als Widerspruch gefallen, ein doppelter Ort hätte die ganze Szene verworfen. Beides ist für umgeleitete Entitäten abgefangen.
- Mehrere gleichnamige Gegenstände mit verschiedenen Besitzern: Nur den ersten zu prüfen hätte eine weitere Dublette erzeugt.
- Ein vorhandener Test legte als neuen Ort einen Namen an, den die Testwelt schon kennt; er nutzt jetzt einen neuen Namen.
- Ergebnis: Backend 1587 bestanden, 115 übersprungen (PostgreSQL); Tools 182 bestanden. Wirkung mit echtem Modell nicht gemessen.

### Decided

- Siehe Kopf; die beiden Punkte hat die Umsetzung festgelegt, der Owner hat sie noch nicht bestätigt.

### Open

- Siehe Kopf.

## 2026-12-25 — Prüfung mit den geloggten Antworten

### Discussed

- Code gegen Spec und `story-turn` Regel 4 gelesen, Tests selbst wiederholt: Backend 1587 bestanden, 115 übersprungen; Tools 182 bestanden.
- Die sieben geloggten Extraktionsantworten des ausgewerteten Spiels ohne Modell durch die Freigabe geschickt. Gegenprobe mit dem alten Code: gleiche neue Einträge (9 von 9) und gleiche Zahl verworfener Einträge (20) wie im Spiel.
- Mit der Namenssperre: 7 statt 9 neue Einträge. Die zwei weggefallenen sind die beiden doppelten Figuren aus Zug 9. Die dritte doppelte Figur entstand vor Beginn des Loggens und ist deshalb nicht nachspielbar.
- Alle Lampen bleiben, wie erwartet: Sie heißen jedes Mal anders. Das ist Sache von `TASK-099` und `TASK-100`.

### Open

- Siehe Kopf.

## 2026-12-25 — Offene Punkte geklärt

### Discussed

- Der Owner lässt die Umleitung auch neben einem verbrauchten Gegenstand gelten. Der gelegentlich fehlschlagende Test ist mit `TASK-095` behoben.

### Decided

- Keine Ausnahme von der Umleitung (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-25 — Verbrauchter Gegenstand geändert

### Discussed

- Beide Umsetzungen von `TASK-102` behandelten den Fall verschieden; ohne Beziehung zum neuen Gegenstand fehlten bei der Umleitung danach beide.

### Decided

- Mit der gewählten Fassung von `TASK-102` zählt ein gültig verbrauchter Gegenstand nicht als vorhanden, der neue wird angelegt (Owner, 2026-12-25).

### Open

- Siehe Kopf.

## 2026-12-26 — Abgeschlossen

### Discussed

- Der Owner bestätigt alle wartenden Einträge vor dem zweiten Testspiel. Was nur ein echtes Modell zeigt, wird in `TASK-104` bewertet.

### Decided

- Abgeschlossen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
