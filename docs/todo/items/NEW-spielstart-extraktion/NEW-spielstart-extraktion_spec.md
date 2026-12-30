# NEW-spielstart-extraktion — Spec

## Was und warum

Der Spielstart hat heute eine eigene Extraktion: ein Aufruf mit eigenem Port,
Schema und Prompt (`worldstate_initialization`). Der Zug nutzt
`ExtractStoryTurnChanges`, aufgeteilt in bis zu drei gleichzeitige Aufrufe.
Künftig nutzt der Start dieselbe Operation mit einer leeren Welt. Neues in der
Extraktion (etwa Wissen und Sichtbarkeit aus `TASK-049`) wird dann nur einmal
gebaut. Die Freigabe ist schon gemeinsam (`ApproveWorldChanges`).

## Aufbau

```text
Top-Level Composite: ProposeGameRun
└── Composite Level 1: InitializeStory
    ├── Leaf: GenerateInitialStoryState        (liefert zusätzlich den Titel)
    ├── Composite Level 2: ExtractStoryTurnChanges   (derselbe wie in PlayStoryTurn)
    │   ├── SelectExtractionExcerpt
    │   └── MergeExtractionParts
    ├── Composite Level 2: ApproveInitialWorld
    │   ├── Leaf: ResolveStartScene
    │   └── ApproveWorldChanges                (schon gemeinsam)
    └── Leaf: ReconcileSeedCharacter           (unverändert)
```

Der Ablauf steht sichtbar in `InitializeStory`. Die Bausteine kommen per
Constructor Injection; verdrahtet wird in `_compose_propose_game_run`. Die
Extraktion für Start und Zug baut derselbe Composition Builder
(`build_extract_story_turn_changes`) mit derselben Einstellung
`[extraction] parts`.

## Wiederverwendet

| Baustein | Verwendung am Start |
|---|---|
| `ExtractStoryTurnChanges` | mit `WorldState()` und ohne gesteuerte Figuren |
| `TurnExtractionPort`, Adapter, Schema, Teil-Prompts | unverändert |
| `TurnCallPool`, `TurnSchedulePolicy` | Obergrenze gleichzeitiger Aufrufe wie im Zug |
| `ApproveWorldChanges`, `ReconcileSeedCharacter` | wie heute |
| `extraction_model_failure`, `default_run_title` | Fehler und Ersatztitel wie heute |

## Änderungen

- `ExtractStoryTurnChangesRequest` bekommt die typisierte Angabe `opening`
  (Vorgabe: nein). Ist sie gesetzt, kommt zu jedem Aufruf die kurze
  Prompt-Aufgabe `worldstate_extraction_opening` hinzu.
- `worldstate_extraction_opening` sagt nur, was am Start anders ist: Es gibt
  noch nichts, alles Etablierte ist neu; der Schauplatz ist anzulegen; jede
  anwesende Figur bekommt ein `located_in`, auch der Erzähler („Ich“, „Du“);
  auch bleibende Umstände von vor der Eröffnung zählen als dauerhafte Fakten.
- `ApproveInitialWorld` und `ResolveStartScene` arbeiten mit
  `TurnChangeCandidate` statt `WorldInitializationCandidate`. Übernommen werden
  nur neue Entitäten, neue Beziehungen, neue Fakten und Szene.
- Die Eröffnung liefert `suggested_title` im Schema und im Prompt
  `story_initialization`. Fehlt er oder ist er leer, gilt `default_run_title`.
- `InitializeStory` übersetzt Fehler der Extraktion in
  `StoryInitializationError` mit der Stufe `WORLD_EXTRACTION`; die API-Antworten
  bleiben gleich.
- Entfällt: `initial_world_extraction.py`, `InitialWorldExtractionPort` mit
  Request, Adapter, Routing und Schema, `WorldInitializationCandidate`,
  `InitialExtractionPromptSelectionResolver` und die Prompt-Aufgabe
  `worldstate_initialization`. Die gemeinsam genutzten Candidate-Typen in
  `llm/initial_extraction.py` bleiben.
- `tools/content_log_overview.py` ordnet die Aufrufe weiter dem Spielstart zu,
  auch bei alten Logs.

## Randbedingungen

- Domäne, Datenbank, API und Frontend ändern sich nicht.
- Der Schalter für das Welt-Tracking gilt weiter nur für Züge (§6c).
- Scheitert ein Teil zweimal, scheitert der Start; es gibt nie eine Teilwelt.
- Beim Entfernen einer Prompt-Aufgabe ist zu prüfen, dass eine vorhandene
  Datenbank mit dem alten Eintrag weiter lädt.

## Regeländerungen (Vorschlag, noch nicht freigegeben)

1. `llm-integration` §5a, neuer Punkt: "A successful Story-initialization result
   MAY contain a suggested title. It is a display suggestion; without one the
   Application uses its default title."
2. `llm-integration` §6a, die ersten drei Punkte werden ersetzt durch:
   "The initial WorldState MUST be extracted by the same operation, port,
   schema, and split as a turn (§6), run against an empty WorldState after
   successful Story initialization. The only difference MAY be one additional
   prompt task for the opening. The request carries no player-character seed,
   initial user prompt, or Story prompt category. Of the result only new
   entities, links, facts, and the scene are used."
3. `llm-integration` §6a, letzter Punkt: Statt „MUST NOT retry automatically“
   gilt "A failed part is retried once, as in a turn. If it fails again, there
   is no proposal. Initial extraction MUST NOT persist any result."
4. `prompt-profile` Regel 4, Ergänzung: "At game start one additional task for
   the opening MAY be used with each of them."
5. `architecture.md`, Tabelle Scopes: Der Pfad `initial_world_extraction.py`
   entfällt.

Leeres Wissen und öffentliche Sichtbarkeit in §6a bleiben hier stehen. Das
ändert erst `TASK-049`.

## Risiken

- Dauerhafte Fakten: Der Zug-Prompt ordnet im Zweifel die kürzere Stufe zu. Im
  ersten Testspiel galten 69 von 69 Fakten als momentan und fielen weg. Die
  heutige Start-Extraktion kennt keine Einordnung und behält alle. Der Start
  kann also Fakten verlieren; deshalb der Zusatz im Eröffnungs-Prompt und die
  Prüfung in Kriterium 6.
- Verweise über Teile hinweg: Beziehungen und Fakten nennen neue Einträge mit
  Namen. Weicht der Name ab, fällt der Eintrag weg. Am Start ist alles neu, das
  trifft ihn also stärker als einen Zug.
- Mit nur einem Aufruf gleichzeitig dauert der Start länger.

## Betroffene Dateien

- Anwendung: `initialize_story.py`, `story_initialization.py`,
  `extract_story_turn_changes.py`, `world_approval/approve_initial_world.py`,
  `world_approval/resolve_start_scene.py`, `llm/` (Contracts, Ports,
  `prompt_selection.py`)
- Infrastruktur: `openai_compatible/story_initialization_wire.py`,
  `narration_wire.py`, `provider_router.py`, `prompts.py`,
  `Backend/prompts/story.base/1.toml`
- Verdrahtung: `api/app.py`
- Docs: `llm-integration`, `application-composition`, Kataloge, Techdocs
