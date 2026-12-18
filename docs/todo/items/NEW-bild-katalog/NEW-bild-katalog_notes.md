# NEW-bild-katalog — Bildkatalog: Typen, TOML-Parser, Persistenz und Import

## State

- Goal/Status: Umgesetzt, verifiziert und bestätigt; abgeschlossen (Commit 3da0ed1, 2026-12-18).
- Next step: Keiner; der Live-Test gegen Modal läuft über `TASK-041` und braucht die Kostenfreigabe des Eigentümers.
- Open: Keine.
- Decided:
  - Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`. (2026-12-17)
  - Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures. (2026-12-17)
  - `[settings].max_loras` der Datei wird vom Story-Game ignoriert; die Obergrenze liegt in der Admin-Einstellung. (2026-12-17)
- References: Story NEW-bild-steuerung (Notes und Spec), Spec dieses Tasks

State confirmed after entry 2026-12-18 — Umsetzung abgeglichen und bestätigt (7e4282cc807f)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- Nur Bildmodelle mit Adapter Modal und Bild-LoRAs werden importiert; Rest steht mit Grund in `skipped`.
- Import ist ein Upsert und löscht nichts; Datei bleibt außerhalb von Git, Tests mit erfundenen Fixtures.
- `[settings].max_loras` der Datei wird vom Story-Game ignoriert; die Obergrenze liegt in der Admin-Einstellung.

### Open

- Keine.

## 2026-12-18 — Umsetzung abgeglichen und bestätigt

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“. Die Umsetzung steht auf main (siehe Kopf) und wurde gegen die Abschlusskriterien geprüft: Klassen, Migrationen, Endpunkte, Beispielkatalog, `.gitignore`, Tests und Doku sind vorhanden; Backend 1114 Tests (106 ohne Postgres übersprungen) und Frontend 275 Tests grün.

### Decided

- Task vom Eigentümer bestätigt, abgeschlossen.
