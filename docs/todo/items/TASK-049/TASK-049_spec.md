# TASK-049 — Spec

## Was und warum

Domäne, Datenbank, API und Welt-Ansicht kennen Wissen (`KnowledgeEntry`) und
Sichtbarkeit (`Visibility`), aber nichts befüllt sie. Künftig sagt die
Extraktion zu Fakten, wer sie kennt und ob sie geheim sind. Die Anwendung macht
daraus Wissenseinträge und die Sichtbarkeit. Seit `TASK-138` nutzen Start und
Zug dieselbe Extraktion, deshalb wird das nur einmal gebaut. Es gibt keinen
zusätzlichen Modellaufruf.

## Was das Modell beantwortet

Nur der Teil „Fakten“ ändert sich:

| Feld | Bedeutung |
|---|---|
| `added_facts[].known_by` | Figuren, die den neuen Fakt laut Erzählung kennen oder gerade erfahren; darf leer sein |
| `added_facts[].secret` | Wahr nur, wenn die Erzählung zeigt, dass der Fakt verborgen ist oder verborgen gehalten wird; im Zweifel falsch |
| `learned_facts[]` (`handle`, `learned_by`) | Ein schon vorhandener Fakt, von dem weitere Figuren erfahren |

Das Modell wählt keine Sichtbarkeitsstufe. Die vier Stufen auseinanderzuhalten
und eine Figur dazu zu nennen ist für lokale Modelle fehleranfällig; zwei
einfache Fragen genügen, um die Stufe zu berechnen. Anwesenheit allein ist kein
Beleg für Wissen.

## Sichtbarkeit (feste Regel, ohne Modell)

| Fall | Sichtbarkeit |
|---|---|
| nicht geheim | `public` |
| geheim, eine Spielerfigur kennt ihn | `player_known` |
| geheim, nur andere Figuren kennen ihn | `actor_known` mit der ersten, die ihn kannte |
| geheim, niemand kennt ihn | `director_only` |

- Erfährt später jemand einen geheimen Fakt, wird die Stufe neu berechnet. Ein
  öffentlicher Fakt bleibt öffentlich.
- `actor_known` fasst nur eine Figur. Alle Wissenden stehen in den
  Wissenseinträgen; die Welt-Ansicht zeigt sie.
- Beim Vorschlag zum Spielstart steht noch keine Spielerfigur fest. Die
  Bestätigung berechnet die Stufe geheimer Fakten deshalb mit den bestätigten
  Rollen neu.

## Aufbau

```text
Composite: ApproveWorldChanges                 (gemeinsam für Start und Zug)
├── … bisherige Schritte bis ApplyChanges      (liefert zusätzlich: welcher
│                                               Vorschlag wurde welcher Fakt)
├── Composite: ApproveKnowledge                (neu, nach ApplyChanges)
│   └── Leaf: DeriveFactVisibility             (neu)
├── ApproveGoals
└── ReportChanges

Top-Level Composite: ConfirmGameRunProposal
└── Leaf: DeriveFactVisibility                 (derselbe)
```

- `ApproveKnowledge` ist ein eigener Schritt wie `ApproveGoals`. Er sieht die
  Welt nach den übrigen Änderungen und erzeugt `GrantKnowledge` und
  `SetFactVisibility`. Verdrahtet wird in `build_approve_world_changes`.
- `DeriveFactVisibility` enthält nur die Tabelle oben: geheim, Wissende,
  Spielerfiguren → `Visibility`.
- Neue Domänenoperation `SetFactVisibility(fact_id, visibility)`. Neue Fakten
  entstehen wie bisher öffentlich und bekommen ihre Stufe über diesen einen Weg.

## Wiederverwendet

| Baustein | Verwendung |
|---|---|
| `GrantKnowledge`, `KnowledgeEntry`, `Visibility` | unverändert |
| `ExtractStoryTurnChanges`, `MergeExtractionParts` | Wissende neuer Figuren werden über den Namen aufgelöst wie `subject_ref` |
| `References`, Umleitung doppelter Entitäten | Wissen landet bei der vorhandenen Figur |
| `FindEqualEntry` | Ist ein „neuer“ Fakt schon da, geht das Wissen an den vorhandenen |
| `ReportChanges` | Wissen ist ein weiterer Bereich mit denselben Meldungen |
| Speichern, API, Welt-Ansicht | unverändert |

## Regeln der Freigabe

- Jeder Wissenseintrag wird einzeln geprüft. Ist die Figur unbekannt oder kein
  Akteur, fällt nur dieser Eintrag weg, der Fakt bleibt.
- Fällt ein Fakt weg (zum Beispiel als momentan), fällt sein Wissen mit.
- Weiß die Figur den Fakt schon, bleibt der alte Eintrag mit seinem Zug.
- `learned_at` ist die Zugnummer. Für die Eröffnung gilt 1: Züge zählen ab 1,
  Domäne, Datenbank und Regler der Welt-Ansicht lassen nichts Kleineres zu.
  Wissen aus der Eröffnung und aus Zug 1 ist damit nicht unterscheidbar.
- Bestätigung im Wizard: Heute baut sie die Welt ohne Wissen neu auf. Künftig
  behält sie es und entfernt nur Einträge zu gestrichenen Figuren und
  Fakten.

## Story-Prompt

Der Prompt hat heute schon einen Abschnitt `[knowledge]` mit Zeilen wie „Mira
weiß seit Zug 3 von einer der genannten Tatsachen“. Er ist bisher immer leer.
Mit diesem Task würde er sich mit Zeilen füllen, die nicht sagen, worum es
geht. Deshalb nennt künftig die Faktenzeile die Wissenden („… (wissen: Mira,
Jonas)“), und der Abschnitt entfällt. Wie der Story-Prompt mit Geheimem umgeht,
bleibt bei `TASK-080`.

## Nicht Teil dieses Tasks

- Vergessen und erneutes Lernen (`TASK-096`).
- Filtern nach Sichtbarkeit in der Oberfläche oder in der Kontextauswahl.
- Sichtbarkeit von Beziehungen und Weltregeln; sie bleibt öffentlich.
- Nachträgliches Befüllen laufender Spiele: Alte Fakten bleiben öffentlich und
  ohne Wissende, bis die Erzählung sie wieder aufgreift.

## Regeländerungen (vom Owner freigegeben am 2026-12-30)

1. `llm-integration` §6, neuer Punkt: "Extraction MAY state for a fact which
   characters know or learn it and whether the narration keeps it secret. It
   MUST NOT choose a visibility; the Application derives the visibility from
   both and from the player roles."
2. `llm-integration` §6a, erster Punkt, letzter Satz: "Of the result only new
   entities, links, facts with who knows them, and the scene are used."
3. `llm-integration` §6a, Punkt „empty knowledge“ wird ersetzt durch: "Initial
   extraction MUST produce empty rules and goals. Knowledge from the opening
   counts from turn 1. Visibility MUST NOT be treated as an implemented UI
   access policy."
4. `llm-integration` §6b, Ergänzung: "Dropping a character MUST also drop its
   knowledge. The visibility of a secret fact is derived again from the
   confirmed roles."
5. `llm-integration` §8, Tests der Start-Extraktion: "empty knowledge, rules,
   and goals" wird zu "empty rules and goals, knowledge from turn 1".
6. `story-turn` Regel 4, neuer Unterpunkt: "**Knowledge:** Who knows a fact is
   approved entry by entry after the other changes; an unusable entry is
   dropped and the fact stays. Knowledge of a new fact that equals an active
   one goes to that one. A character that already knows a fact keeps its entry.
   The visibility of a secret fact is derived without a model call from who
   knows it; a public fact stays public."

## Risiken

- Das Modell markiert zu viel oder zu wenig als geheim. Das ist im Spiel
  sichtbar, verändert aber die Geschichte noch nicht, weil der Story-Prompt die
  Stufe nicht nutzt.
- Gespeichert wird nur Wissen über gespeicherte Fakten. Werden Geheimnisse als
  momentan eingestuft, fallen sie samt Wissen weg.
- Ein vorhandener Fakt kann nur gelernt werden, wenn er im Weltausschnitt der
  Extraktion steht (höchstens 20 Fakten zu den genannten Figuren und Orten).
- Die Antwort des Fakten-Teils wird etwas länger.

## Betroffene Dateien

- Domäne: `changes.py`, `world.py`
- Anwendung: `llm/initial_extraction.py`, `llm/turn_extraction.py`,
  `merge_extraction_parts.py`, `world_approval/` (`apply_changes.py`,
  `approval_data.py`, `approve_world_changes.py`, `approve_initial_world.py`,
  `build_approve_world_changes.py`, neu `approve_knowledge.py` und
  `derive_fact_visibility.py`), `confirm_game_run_proposal.py`,
  `story_prompt_sections.py`
- Infrastruktur: `openai_compatible/turn_extraction_wire.py`,
  `Backend/prompts/story.base/1.toml` (`worldstate_extraction`,
  `worldstate_extraction_facts`, `worldstate_extraction_opening`)
- Docs: Regeln oben, Interface-Docs, Kataloge, Techdocs
