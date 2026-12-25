# TASK-098 — Namenssperre in der Freigabe und Aliase nur ergänzen

## State

- Goal/Status: Umgesetzt, geprüft und auf `claude/quirky-maxwell-675v62` zusammengeführt; noch nicht in `main`. (2026-12-25)
- Next step: `TASK-100` baut auf `redirect_duplicate_entities.py` auf; Bestätigung durch den Owner nach dem Testspiel. (2026-12-25)
- Open:
  - Verbraucht ein Zug einen Gegenstand und legt im selben Vorschlag einen gleichnamigen neuen an, wird auf den verbrauchten umgeleitet; der neue fehlt danach. Vorschlag: Was derselbe Vorschlag stilllegt, ist kein Ziel der Umleitung (2026-12-25)
  - `test_a_rejected_local_reference_logs_area_and_shape_only` schlägt gelegentlich fehl: Er sucht das Handle im `repr` mit zufälliger `content_id` (bestand schon vorher) (2026-12-25)
  - Ein blankes `pytest` in `Backend` bricht in dieser Cloud-Umgebung beim Sammeln ab, `python -m pytest` läuft (2026-12-25)
- Decided:
  - Gegenstand: Umgeleitet wird auf den ersten gleichnamigen, dessen Besitzer passt, nicht nur auf den ersten in Weltreihenfolge (2026-12-25)
  - Macht erst die Umleitung zwei Beziehungen gleich, bleibt die erste; ein umgeleiteter Ort steht einmal in der Szene (2026-12-25)
- References: Spec TASK-098_spec.md; STORY-024, TASK-099, TASK-100

State confirmed after entry 2026-12-25 — Prüfung mit den geloggten Antworten (92d9b52c264b)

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
