# TASK-116 — Bausteine nur noch in der Verdrahtung erzeugen

## State

- Goal/Status: Vorgehen vom Owner bestätigt, nicht begonnen. (2026-12-26)
- Next step: Umsetzen, sobald alle Tasks der Story besprochen sind. (2026-12-26)
- Open: nichts
- Decided:
  - Alle Bausteine übergeben, Standardzusammenstellungen in Builder-Funktionen (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-116_spec.md; `docs/development/architecture.md` Regeln 2 und 4, `docs/development/interfaces/application-composition.md`; `TASK-118` (sichert das Ergebnis)

State confirmed after entry 2026-12-26 — Bestätigt (1d215b32df02)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- **Verstoß gegen Regel 2** (`apply` darf keine versteckte Fabrik sein): `extract_story_turn_changes.py:180` erzeugt `MergeExtractionParts()` mitten im Ablauf.
- **Unschön, aber erlaubt** (Regel 2 lässt Vorbereitung im Konstruktor zu): sieben Operationen haben eingebaute Standardbausteine.

| Art | Operationen |
|---|---|
| Ersatz im Konstruktor (`x or X()`) | `ApproveInitialWorld`, `ApproveStoryTurnChanges`, `InitializeStory`, `SelectSceneImageWorld` |
| Standardwert im Parameter | `ApproveWorldChanges` (zehn Bausteine), `ExtractStoryTurnChanges`, `RequestSceneImage` |

- Folge: `api/app.py` übergibt `ApproveWorldChanges` nur die Diagnose. Dass zehn Regeln dranhängen, sieht man dort nicht.
- `ApproveWorldChanges` erzeugt außerdem `ReportCleanedItems` fest im Konstruktor.
- `api/app.py` hat 850 Zeilen, `lifespan` 156. Vier Zusammenstellungen stehen direkt darin statt in einem `_compose_…`: Prompt-Sätze, Bildkatalog, Welt-Tracking, Szenenbild-Automatik. `PostgresImageCatalogStore` und `PostgresImageGenerationSettingStore` werden zweimal erzeugt (Zeilen 289/290 und 299/300).
- **Vorschlag:** Builder-Funktionen neben der Operation, wie es `build_story_turn_context_selection` schon vormacht. Tests rufen denselben Builder auf.
- `TASK-114` ändert denselben Konstruktor. Wer zuerst kommt, legt den Builder für die Freigabe an.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen

### Discussed

- Alle sieben Operationen mit eingebauten Standardbausteinen bekommen sie künftig übergeben, ohne Ersatz. Vergisst man einen, startet das Backend nicht, statt still den Standard zu nehmen.
- Standardzusammenstellungen stehen in Builder-Funktionen neben der Operation; App, Tests und Vergleichs-Tool benutzen dieselben.
- In `api/app.py` bekommen Prompt-Sätze, Bildkatalog, Welt-Tracking und Szenenbild-Automatik eigene Builder, die Speicher werden je einmal erzeugt. `app.py` bleibt die eine Stelle für die Verdrahtung.
- Ausnahme: `NullDiagnosticsLog()` als Standard bleibt. Es ist kein fachlicher Baustein, sondern „nicht protokollieren“, und erspart Tests viel Aufbau.
- Der Builder für die Freigabe entsteht schon mit `TASK-114`.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Welche Bausteine, Python oder TOML

### Discussed

- Frage des Owners: Um welche Bausteine geht es, und gehören sie in Python-Dateien oder in TOML wie bei den Prompts?

| Operation | eingebauter Baustein | Aufgabe |
|---|---|---|
| `ExtractStoryTurnChanges` | `SelectExtractionExcerpt`, `MergeExtractionParts` | Ausschnitt der Welt für das Modell wählen, Teilantworten zusammenführen |
| `ApproveWorldChanges` | zehn Einzelregeln, `ReportCleanedItems` | Änderungen prüfen und bereinigen |
| `ApproveStoryTurnChanges`, `ApproveInitialWorld` | `ApproveWorldChanges` | gemeinsame Freigabe |
| `InitializeStory` | `ReconcileSeedCharacter` | eigene Figur mit der erkannten abgleichen |
| `RequestSceneImage` | `SelectSceneImageWorld` | Figuren und Orte für das Bild wählen |
| `SelectSceneImageWorld` | `ResolveMentionedEntities` | im Text genannte Einträge finden |

- Python: Es sind Programmschritte mit Logik, keine Texte oder Werte. In TOML oder der Datenbank stehen Texte (Prompts), Zahlen, Modellnamen und Schalter.
- Einige Zahlen stehen heute fest im Code, etwa wie viele Einträge und Züge das Modell sieht (`SelectionBudget`, `ExtractionExcerptLimits`). Sie könnten in `app.toml`; das ist nicht Teil dieses Tasks.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Liste der Bausteine und Vorgehen vorgelegt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.
