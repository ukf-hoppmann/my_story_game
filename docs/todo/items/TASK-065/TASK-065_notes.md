# TASK-065 — Bildkatalog: Typen, TOML-Parser, Persistenz und Import

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in 3da0ed1. (2026-12-25)
- Next step: Keiner; Archivieren und Löschen von Katalogeinträgen ist `TASK-071`. (2026-12-25)
- Open: Keine.
- Decided:
  - Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`. (2026-12-17)
  - Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures. (2026-12-17)
  - `[settings].max_loras` der Datei wird nur auf 1 bis 10 geprüft und nicht übernommen; die Obergrenze liegt in der Admin-Einstellung. (2026-12-25)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `TASK-071`; `Backend/configs/image-catalog.example.toml`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (422f4a4f2211)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`.
- Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures.
- `[settings].max_loras` der Datei wird vom Story-Game ignoriert; die Obergrenze liegt in der Admin-Einstellung.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Genauer gefasst: `[settings].max_loras` wird nicht völlig ignoriert; ein Wert außerhalb von 1 bis 10 lehnt die Datei ab.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
