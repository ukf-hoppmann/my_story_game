# TASK-116 — Bausteine nur noch in der Verdrahtung erzeugen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Alle Bausteine übergeben, Standardzusammenstellungen in Builder-Funktionen (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-116_spec.md; `docs/development/architecture.md` Regeln 2 und 4, `docs/development/interfaces/application-composition.md`; `TASK-118` (sichert das Ergebnis)

State confirmed after entry 2026-12-26 — Abschluss (20780ee75c2d)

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

## 2026-12-26 — Umsetzung

### Discussed

- Die Operationen der Spec bekommen ihre Bausteine als Pflichtparameter. Neue Builder stehen im Modul der jeweiligen Operation (`build_extract_story_turn_changes`, `build_approve_story_turn_changes`, `build_approve_initial_world`, `build_initialize_story`, `build_select_scene_image_world`, `build_request_scene_image`); App, Tests und Vergleichs-Tool benutzen sie.
- `ApproveInitialWorld` hat kein `new_id` mehr: Es diente nur dazu, sich die Freigabe selbst zu bauen.
- `api/app.py` hat eigene Builder für Prompt-Sätze, Bildkatalog, Welt-Tracking und Szenenbild-Automatik; Bildkatalog- und Einstellungsspeicher werden einmal erzeugt.
- Suche per AST über die Anwendungsschicht (Erzeugung von Klassen mit `apply` und Aufrufe von Buildern): vorher 7 Stellen, genau die der Spec (`ReconcileSeedCharacter`, `MergeExtractionParts`, zweimal die Freigabe, `SelectSceneImageWorld`, `ResolveMentionedEntities`, Ausschnittwahl); keine weiteren. Nachher nur noch Builder. Verbleibend: `ReplaceTextHandles` nutzt den privaten Helfer `_Replacer`, der aus den Werten der Anfrage entsteht und kein Baustein ist.
- Geprüft: Backend 2583 bestanden, 10 übersprungen (LM Studio); Tools 187 bestanden; mypy unverändert 36 Meldungen. App mit echter Datenbank gestartet und beendet; Reihenfolge beim Start und Schließen wie vorher.

### Decided

- Nichts Neues.

### Open

- Nichts.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-116` ist abgeschlossen (Owner).

### Open

- Nichts.
