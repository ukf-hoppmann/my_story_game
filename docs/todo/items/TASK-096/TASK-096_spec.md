# TASK-096 — Spec

## Was und warum

Dauerhafte Fakten, Geheimnisse und Gegenstände im Besitz einer Figur bleiben
heute für immer aktiv, auch wenn sie erledigt sind. Die Welt läuft voll, und der
Story-Prompt nimmt bei mehr als 20 passenden Fakten die ältesten; neue fallen
heraus. Künftig prüft das Modell regelmäßig die älteren Einträge und nennt, was
keine Rolle mehr spielt. Die Anwendung markiert es als nicht mehr aktiv. Es
verschwindet aus allen Prompts und bleibt im Verlauf der Welt-Ansicht.

## Ablauf

1. Aufgeräumt wird in dem Zug, in dem auch eine Zusammenfassung fällig ist, und
   nur, wenn es Einträge ohne Schonfrist gibt. Bei ausgeschalteter
   Weltverfolgung nie.
2. Der Aufruf läuft neben Extraktion, Hauptquest und Zusammenfassung.
3. Die Freigabe des Zuges prüft die Antwort nach allen anderen Änderungen. Was
   der Zug gerade benutzt, bleibt.
4. Alles wird mit dem Zug zusammen gespeichert. Zurückspulen holt es zurück.

## Was das Modell bekommt und beantwortet

Bekommt (nie die Eingabe des Spielers):

- die älteren Fakten mit Handle, wer sie kennt und ob sie geheim sind
- die älteren Gegenstände mit Handle, Besitzer oder Ort
- die offene Hauptquest, die letzten Zusammenfassungen, die Erzähltexte seit der
  letzten Zusammenfassung und den neuen

Antwortet mit einer Liste `obsolete[]` aus `handle` und `reason`:

| `reason` | Bedeutung | Beispiel |
|---|---|---|
| `erledigt` | abgeschlossen, ohne offene Folgen | die Schuld ist bezahlt |
| `ueberholt` | ein neuerer Eintrag sagt es anders oder ebenso | doppelter Fakt |
| `belanglos` | hat keine Folgen mehr für die Geschichte | ein Apfel in der Tasche |

- Bleiben sollen: bleibende Eigenschaften einer Figur, offene Versprechen und
  Schulden, was die Hauptquest berührt, und Geheimnisse, die noch nicht
  aufgedeckt sind. Lange nicht erwähnt ist allein kein Grund. Im Zweifel bleibt
  der Eintrag.
- Ein Geheimnis darf weg, wenn es aufgedeckt und verarbeitet ist oder niemand
  mehr davon betroffen ist.

## Feste Schutzregeln (ohne Modell)

| Regel | Wert |
|---|---|
| Schonfrist eines Fakts | 10 Züge |
| Schonfrist eines Gegenstands | 5 Züge |
| Höchstens je Durchgang entfernt | 5 Fakten, 3 Gegenstände |

- Fakten und Entitäten merken sich dafür den Zug, seit dem sie dabei sind
  (`active_since`). Die Eröffnung zählt als Zug 1. Kommt etwas zurück, beginnt
  die Schonfrist neu.
- Erst nach der Schonfrist wird ein Eintrag dem Modell vorgelegt. Er geht dann
  nicht von selbst weg; das Modell muss ihn nennen.
- Eine Mindestmenge gibt es nicht: Auch in einer kleinen Welt kann alles
  Erledigte verschwinden.
- Einträge aus laufenden Spielen haben keine Zugnummer. Sie gelten als alt und
  haben keine Schonfrist.
- Szenen-Fakten werden nicht vorgelegt, sie laufen ohnehin ab.
- Nicht vorgelegt wird ein Gegenstand, den die neue Erzählung nennt oder der
  noch etwas enthält.
- Verworfen wird ein Vorschlag, wenn derselbe Zug den Eintrag ändert, verknüpft,
  erneut nennt, jemand den Fakt gerade erfährt oder der Eintrag schon weg ist.
- Dieser Schutz gilt nur für das Aufräumen. Die übrigen Regeln gehen vor: Was
  im selben Zug verbraucht, widerlegt oder beim Szenenwechsel liegen gelassen
  wird, ist weg, auch wenn es gerade benutzt wurde.
- Figuren, Orte, Beziehungen, Ziele und Weltregeln räumt niemand auf.
- Die Werte sind Konstanten, keine Einstellung.

## Was mitgeht und was zurückkommt

- Wissen über einen Fakt verschwindet mit ihm (`active_knowledge`).
- Besitz und Ort eines Gegenstands verschwinden mit ihm (`active_links`).
- Taucht ein entfernter Gegenstand wieder auf, wird der alte wieder aktiv, wenn
  sein Ort oder neu sein Besitzer zur Szene gehört (`FindReturningItems`).
- Wird ein entfernter Fakt wieder wichtig, legt die Extraktion ihn neu an.

## Aufbau

```text
Top-Level Composite: PlayStoryTurn
├── Composite: TidyWorld                       (neu, neben Extraktion und Quest)
│   ├── Leaf: SelectTidyCandidates             (neu, Schutzregeln, ohne Modell)
│   └── Leaf: FindObsoleteEntries              (neu, der Modellaufruf)
└── Composite: ApproveStoryTurnChanges
    └── Composite: ApproveWorldChanges
        ├── … ApplyChanges, ApproveKnowledge
        ├── Leaf: ApproveTidying               (neu, vor ApproveGoals)
        └── ApproveGoals, ReportChanges
```

- `TidyWorld` ist gebaut wie `FollowMainQuest`: Sein Ergebnis ist ein Vorschlag,
  ein gescheiterter Aufruf wird protokolliert und kostet nie den Zug. Ein
  zweiter Versuch entfällt, der nächste Durchgang kommt von selbst.
- Eigener Port `WorldTidyPort`, eigene Prompt-Aufgabe `world_tidy`, Modell der
  Extraktion.
- Beim Spielstart gibt es keinen Vorschlag zum Aufräumen, der Schritt entfällt.

## Dazu: neueste Fakten zuerst

`ApplySelectionBudget` behält bei mehr als 20 Fakten künftig die neuesten statt
der ältesten, wie es der Weltausschnitt der Extraktion schon tut. Eine Auswahl
nach Wichtigkeit bleibt bei `TASK-080`.

## Wiederverwendet

| Baustein | Verwendung |
|---|---|
| `DeactivateFact`, `DeactivateEntity`, `inactive_at` | unverändert; `active_since` folgt demselben Muster (Migration mit zwei leeren Spalten, wie 018) |
| `SummaryPolicy.window` | bestimmt den Takt und die Erzähltexte |
| `TurnCallPool` | reiht den Aufruf hinter den übrigen ein |
| Aufbau von `CheckMainQuest` und seinem Adapter | Vorlage für Aufruf und Schema |
| `ResolveMentionedEntities` | erkennt genannte Gegenstände |
| `_fact_line`, `_entity_line` | Darstellung der Einträge |
| `ReportChanges`, Verlauf der Welt-Ansicht | Meldungen und Anzeige |

## Vorgeschlagene neue Beschreibung im Backlog

- Titel: „Unwichtig Gewordenes aufräumen“
- Ziel: Fakten, Geheimnisse, Wissen und Gegenstände, die keine Rolle mehr
  spielen, verschwinden regelmäßig aus dem aktiven Spiel und bleiben als
  Verlauf sichtbar.
- Kriterien:
  1. Im Takt der Zusammenfassung nennt das Modell unter den älteren Fakten und
     Gegenständen, was erledigt, überholt oder belanglos ist.
  2. Fakten und Gegenstände merken sich, seit welchem Zug sie dabei sind, und
     haben eine Schonfrist. Feste Regeln schützen gerade Benutztes und
     begrenzen die Menge je Durchgang.
  3. Entferntes fehlt samt Wissen in allen Prompt-Eingaben und steht im Verlauf
     der Welt-Ansicht.
  4. Ein gescheiterter Aufruf kostet nie den Zug.
  5. Passen zu viele Fakten in den Story-Prompt, gewinnen die neuesten.
  6. Die Änderungen sind getestet und in den Techdocs beschrieben.
- `STORY-022`, Kriterium 5: „Unwichtig gewordene Fakten, Geheimnisse und
  Gegenstände werden regelmäßig aufgeräumt (`TASK-096`).“

## Regeländerungen (brauchen die Freigabe des Owners)

1. `llm-integration`, neuer Abschnitt "6e. Tidying the world": "What no longer
   matters MUST be asked in a call of its own, with its own port and prompt task
   and the model of turn Extraction. It runs only in a turn whose summary is
   due, only with world tracking enabled, and only when there are older entries
   to judge. It receives those facts and items, the open main quest, the latest
   summaries, and the narrations since the last summary, never the player's
   input. The answer is a candidate (§6). A failed call MUST NOT fail the turn
   and is not repeated."
2. `story-turn` Regel 4, neuer Unterpunkt nach „Knowledge“: "**Tidying:** Facts
   and items the tidying call names as no longer relevant are marked inactive
   after the other changes. Every fact and entity stores since which turn it is
   active. Entries within a fixed grace period, scene facts, items that hold
   something, and whatever the same turn uses are not tidied by a fixed policy,
   which also limits how many leave per turn. The other rules on what leaves the
   world apply regardless. Characters, places, links, goals, and rules are never
   tidied."
3. `story-turn` Regel 4, „Scene“, vorletzter Satz: "… is not created when the
   place of that item **or its owner** is in the scene before or after the turn
   …".
4. `story-turn` Regel 6: "(story, extraction, main quest, **tidying,** summary)".

## Tests

- Auswahl: Schonfrist an der Grenze, nach Rückkehr und ohne Zugnummer;
  jede weitere Schutzregel; nichts vorzulegen = kein Aufruf.
- Aufruf: Schema, unbekannte Handles, leere und kaputte Antwort.
- Freigabe: Fakt, Geheimnis samt Wissen, Gegenstand samt Besitz; Obergrenze;
  alles, was derselbe Zug benutzt.
- Zugablauf: nur bei fälliger Zusammenfassung, nicht ohne Weltverfolgung,
  gescheiterter Aufruf, Zahl gleichzeitiger Aufrufe.
- Rückkehr eines Gegenstands über den Besitzer; Budget behält die neuesten.
- Durchgehend mit PostgreSQL: aufräumen, neu laden, Prompt des nächsten Zuges
  ohne das Entfernte, zurückspulen.

## Nicht Teil dieses Tasks

- Vergessen durch die Handlung (`NEW-figur-vergisst`).
- `active_since` in API und Welt-Ansicht zeigen.
- Von Hand entfernen oder zurückholen, eigene Einstellung für den Takt.
- Alte Fakten verdichten.

## Risiken

- Das Modell entfernt Wichtiges oder zu wenig. Dagegen stehen Schutzregeln,
  Obergrenze und Verlauf; wie gut es urteilt, zeigt nur ein längeres Spiel mit
  dem echten Modell.
- Alle paar Züge ein Aufruf mehr; der Zug kann dann etwas länger dauern.
- Ein Fakt über eine Figur, die lange fehlt, kann vor ihrer Rückkehr weg sein.

## Betroffene Dateien

- Neu: `application/world_tidying/` (`tidy_world.py`,
  `select_tidy_candidates.py`, `find_obsolete_entries.py`, Modelle),
  `world_approval/approve_tidying.py`, Port unter `application/llm/`, Schema und
  Adapter unter `openai_compatible/`; Eintrag in der Scope-Tabelle der
  Architektur (`story-turn`)
- Domäne und Datenbank: `active_since` in `world.py`, `changes.py`, neue
  Migration, `row_mapping.py`, `world_writer.py`; gesetzt in `build_changes.py`,
  `build_entity_changes.py`, `reconcile_seed_character.py`
- Geändert: `play_story_turn.py`, `world_approval/` (`approve_story_turn_changes`,
  `approve_world_changes`, `build_approve_world_changes`,
  `find_returning_items`, `report_changes`), `apply_selection_budget.py`,
  `llm/prompt_selection.py`, `infrastructure/llm/prompts.py`,
  `Backend/prompts/story.base/1.toml`, `api/app.py`, Diagnose
- Docs: Regeln oben, Interface-Docs, Kataloge, Techdocs
