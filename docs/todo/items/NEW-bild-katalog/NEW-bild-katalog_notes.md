# NEW-bild-katalog — Bildkatalog: Typen, TOML-Parser, Persistenz und Import

## State

- Goal/Status: Spec geschrieben; wartet auf das Go des Owners.
- Next step: Umsetzen in der Reihenfolge der Story-Spec.
- Open: Keine.
- Decided:
  - Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`. (2026-12-17)
  - Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures. (2026-12-17)
  - `[settings].max_loras` der Datei wird vom Story-Game ignoriert; die Obergrenze liegt in der Admin-Einstellung. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-17 — Zuschnitt (6b562aa74cee)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`.
- Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures.
- `[settings].max_loras` der Datei wird vom Story-Game ignoriert; die Obergrenze liegt in der Admin-Einstellung.

### Open

- Keine.
