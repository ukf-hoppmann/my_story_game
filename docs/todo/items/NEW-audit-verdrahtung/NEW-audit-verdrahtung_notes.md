# NEW-audit-verdrahtung — Bausteine nur noch in der Verdrahtung erzeugen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Plan vorlegen und Freigabe einholen. (2026-12-26)
- Open: nichts
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `docs/development/architecture.md` Regeln 2 und 4, `docs/development/interfaces/application-composition.md`; `NEW-audit-architekturtests` (sichert das Ergebnis)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (df8b847d5cd9)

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
- `NEW-audit-weltfreigabe` ändert denselben Konstruktor. Wer zuerst kommt, legt den Builder für die Freigabe an.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.
