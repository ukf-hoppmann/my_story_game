# TASK-116 — Bausteine nur noch in der Verdrahtung erzeugen (Spec)

## Ziel

Welche Bausteine eine Operation benutzt, steht an einer sichtbaren Stelle. Keine Operation erzeugt eine andere.

## Übergeben statt eingebaut

| Operation | Baustein |
|---|---|
| `ExtractStoryTurnChanges` | `SelectExtractionExcerpt`, `MergeExtractionParts` |
| `ApproveWorldChanges` | alle Schritte und Einzelregeln (entsteht mit `TASK-114`) |
| `ApproveStoryTurnChanges`, `ApproveInitialWorld` | `ApproveWorldChanges` |
| `InitializeStory` | `ReconcileSeedCharacter` |
| `RequestSceneImage` | `SelectSceneImageWorld` |
| `SelectSceneImageWorld` | `ResolveMentionedEntities` |

- Pflichtparameter ohne Ersatz; fehlt einer, startet das Backend nicht.
- Ausnahme: `NullDiagnosticsLog()` und Wertobjekte (Grenzen, Zahlen) dürfen Standardwerte bleiben.
- Standardzusammenstellungen stehen in Builder-Funktionen neben der Operation, wie `build_story_turn_context_selection`. App, Tests und Vergleichs-Tool benutzen dieselben.

## `api/app.py`

- Bleibt die eine Stelle für die Verdrahtung.
- Eigene Builder für Prompt-Sätze, Bildkatalog, Welt-Tracking und Szenenbild-Automatik; `lifespan` ruft nur noch auf.
- Jeder Speicher wird einmal erzeugt.

Verhalten unverändert.
