# TASK-098 — Namenssperre in der Freigabe und Aliase nur ergänzen

## State

- Goal/Status: Umgesetzt auf `claude/task-098-namenssperre`, Tests grün; Prüfung und Zusammenführen stehen aus. (2026-12-25)
- Next step: Prüfen und mit `TASK-099` zusammenführen, danach `TASK-100`. (2026-12-25)
- Open:
  - Verbraucht ein Zug einen Gegenstand und legt im selben Vorschlag einen gleichnamigen neuen an, wird auf den verbrauchten umgeleitet; der neue fehlt danach (2026-12-25)
  - `test_a_rejected_local_reference_logs_area_and_shape_only` schlägt gelegentlich fehl: Er sucht das Handle im `repr` mit zufälliger `content_id` (bestand schon vorher) (2026-12-25)
  - Ein blankes `pytest` in `Backend` bricht in dieser Cloud-Umgebung beim Sammeln ab, `python -m pytest` läuft (2026-12-25)
- Decided:
  - Gegenstand: Umgeleitet wird auf den ersten gleichnamigen, dessen Besitzer passt, nicht nur auf den ersten in Weltreihenfolge (2026-12-25)
  - Macht erst die Umleitung zwei Beziehungen gleich, bleibt die erste; ein umgeleiteter Ort steht einmal in der Szene (2026-12-25)
- References: Spec TASK-098_spec.md; STORY-024, TASK-099, TASK-100

State confirmed after entry 2026-12-25 — Umsetzung (b86f528d7ee8)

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
