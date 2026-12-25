# TASK-070 — Bildsteuerung: Integrationstest, Doku und Betrieb

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-18 bestätigt; umgesetzt in 2639568 und 5f0e30d. (2026-12-25)
- Next step: Keiner; der Lauf gegen echtes Modal gehört zu `TASK-041` und braucht die Kostenfreigabe des Owners. (2026-12-25)
- Open: Keine.
- Decided:
  - `*.local.toml` in `.gitignore`, Beispieldatei `Backend/configs/image-catalog.example.toml` mit erfundenen Einträgen. (2026-12-17)
  - `TASK-041` ist angepasst, `TASK-040` abgelehnt; Kriterium 4 dieses Tasks entfällt. (2026-12-17)
  - Der Ablauf vom Import bis zum Render-Aufruf ist mit Fakes in `Backend/tests/api/test_scene_images_integration.py` getestet. (2026-12-25)
- References: Story STORY-018 (Notes und Spec), Spec dieses Tasks; `TASK-041`; `docs/techdocs/operations/szenenbilder.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (e2d4d079f586)

## 2026-12-17 — Zuschnitt

### Discussed

- Zuschnitt und betroffene Entscheidungen aus den Notes der Story; Details dort.

### Decided

- `*.local.toml` in `.gitignore`, Beispieldatei mit erfundenen Einträgen.
- `TASK-041` anpassen nur nach Freigabe des Owners.

### Open

- `TASK-040` und `TASK-041` Entscheidungen des Owners (2026-12-17)

## 2026-12-17 — Rückmeldungen des Owners

### Discussed

- `TASK-041` angepasst und `TASK-040` abgelehnt.

### Decided

- `TASK-041` ist angepasst; Kriterium 4 dieses Tasks entfällt.

### Open

- Keine.

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte noch „Spec geschrieben; wartet auf das Go des Owners“.
- Integrationstest, Beispieldatei, `.gitignore`-Eintrag und Doku sind vorhanden.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
