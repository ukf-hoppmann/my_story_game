# NEW-spielstart-hauptquest — Spec

## Was und warum

Heute gibt es zwei Wege zu einer Hauptquest: Am Start liefert die Eröffnung sie
im selben Aufruf mit (`main_quest_opening`), im Spiel leitet `DeriveMainQuest`
sie in einem eigenen Aufruf ab (`main_quest_next`). Künftig gibt es nur noch den
zweiten. Er kennt Startidee, Verlauf, beendete Quests und abgelehnte Vorschläge
und kommt schon heute ohne Züge aus.

## Aufbau

```text
Composite Level 1: InitializeStory
├── Leaf: GenerateInitialStoryState
├── Composite Level 2: ExtractStoryTurnChanges ─┐ gleichzeitig,
├── Composite Level 2: DraftMainQuest ──────────┘ soweit erlaubt
│   └── Leaf: DeriveMainQuest
├── Composite Level 2: ApproveInitialWorld
└── Leaf: ReconcileSeedCharacter

Top-Level Composite: ProposeMainQuest   (im Spiel)
└── Composite Level 1: DraftMainQuest   (derselbe)
    └── Leaf: DeriveMainQuest
```

`DraftMainQuest` ist der einzige neue Baustein. Er übernimmt aus
`ProposeMainQuest`, was beide brauchen: den zweiten Versuch und das Kürzen der
Texte. Anfrage ist `DeriveMainQuestRequest`, Ergebnis `ProposedMainQuest`.
`ProposeMainQuest` behält die Prüfungen und die Auswahl des Kontexts.

## Verhalten am Start

- Eingabe: Konfiguration, Startidee, die Eröffnung als `narration`, die Namen
  der vorgegebenen Figuren. Zusammenfassungen, Züge und beendete Quests sind
  leer. Ohne vorgegebene Figur fehlt der Abschnitt `[player_characters]`.
- Der Aufruf wartet im `TurnCallPool` hinter der Extraktion
  (`queue_behind`). Mit drei Teilen sind es vier Aufrufe, genau die höchste
  einstellbare Zahl.
- Nur bei `quests_enabled`. Scheitert er zweimal, bleibt die Hauptquest leer und
  der Fehler wird geloggt.
- Er läuft auch bei ausgeschaltetem Welt-Tracking, wie der ganze Spielstart.
- Wizard, Bestätigung und API bleiben unverändert.

## Änderungen

- Der Prompt `main_quest_next` gilt auch für die erste Quest: Er spricht nicht
  mehr nur von der „nächsten“ und nennt den Fall ohne beendete Quest und ohne
  `[player_characters]`. Die ID bleibt, damit vorhandene Datenbanken passen.
- Entfällt: Prompt-Aufgabe `main_quest_opening`, `main_quest_wanted`, das Feld
  `main_quest` im Ergebnis und Schema der Eröffnung.

## Regeländerungen (Vorschlag, noch nicht freigegeben)

1. `llm-integration` §5a: Der Punkt zur Hauptquest in der Eröffnung entfällt.
2. `llm-integration` §6d, statt „Only when the user asks for one …“: "A main
   quest is proposed by one operation with a call of its own and the story
   model: at game start after the opening, and during the game only when the user
   asks for one. It derives the quest from the initial prompt, the summaries,
   the recent turns, and the latest narration. A failed call at game start MUST
   NOT fail the proposal."
3. `llm-integration` §6d, letzter Punkt: "While world tracking is disabled
   (§6c), neither call runs during the game. The proposal at game start is not
   affected."

## Risiken

- Die Eröffnung kennt die Quest nicht mehr. Dafür baut die Quest auf der
  fertigen Eröffnung auf.
- Ein Aufruf mehr mit dem Story-Modell.

## Betroffene Dateien

`main_quest/draft_main_quest.py` (neu, Scope `story-turn` deckt den Ordner ab),
`main_quest/propose_main_quest.py`, `initialize_story.py`,
`story_initialization.py`, `llm/contracts.py`, `llm/prompt_selection.py`,
`story_initialization_wire.py`, `narration_wire.py`, `prompts.py`,
`Backend/prompts/story.base/1.toml`, `api/app.py`; Docs wie in
`NEW-spielstart-extraktion`.
