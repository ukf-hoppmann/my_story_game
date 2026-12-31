# TASK-142 — Spec

## Was und warum

Seit `TASK-049` hält das Spiel fest, welche Figur welchen Fakt seit welchem Zug
kennt. Künftig kann eine Figur einen Fakt auch wieder vergessen, etwa durch
Gedächtnisverlust oder einen Zauber. Der Fakt selbst bleibt in der Welt, nur das
Wissen der Figur endet. Es gibt keinen zusätzlichen Modellaufruf.

Vorhanden sind schon `KnowledgeEntry.forgotten_at`, seine Speicherung, die API
und die Anzeige in der Welt-Ansicht („vergessen Zug N“, Filter, Matrix). Es
fehlt, dass etwas dieses Feld setzt und dass die Prompts es beachten.

## Was das Modell beantwortet

Der Teil „Fakten“ bekommt eine Liste dazu, gebaut wie `learned_facts`:

| Feld | Bedeutung |
|---|---|
| `forgotten_facts[]` (`handle`, `forgotten_by`) | Ein vorhandener Fakt und die Figuren, die ihn laut Erzählung jetzt vergessen haben |

- Vergessen zählt nur, wenn die Erzählung es zeigt. Nicht gemeint: Eine Figur
  erwähnt den Fakt nicht, leugnet ihn, lügt oder kommt nur kurz nicht darauf.
  Im Zweifel bleibt die Liste leer.
- Damit das Modell Wissende gezielt nennen kann, steht im Weltausschnitt der
  Extraktion hinter jedem Fakt, wer ihn kennt („… (wissen: Mira, Jonas)“),
  wie heute schon im Story-Prompt. Das hilft auch bei `learned_facts`.
- In der Eröffnung bleibt die Liste leer. Hat eine Figur vor Spielbeginn etwas
  vergessen, steht sie einfach nicht in `known_by`.

## Regeln der Freigabe

| Fall | Ergebnis |
|---|---|
| Figur kennt den Fakt | Eintrag bleibt, `forgotten_at` = Nummer des Zuges |
| Figur kennt ihn nicht oder hat ihn schon vergessen | nur dieser Vorschlag fällt weg |
| Lernen und Vergessen desselben Fakts durch dieselbe Figur in einem Zug | beide fallen weg (wie bei anderen Widersprüchen) |
| Figur erfährt Vergessenes erneut | der Eintrag gilt wieder, `learned_at` = neuer Zug, `forgotten_at` leer |
| Geheimer Fakt | Sichtbarkeit wird aus denen, die ihn noch kennen, neu berechnet |
| Öffentlicher Fakt | bleibt öffentlich |
| Niemand kennt den Fakt mehr | der Fakt bleibt in der Welt |

- Erneutes Lernen: Domäne und Datenbank erlauben je Figur und Fakt genau einen
  Eintrag. Die frühere Zeitspanne steht danach nur noch in den alten
  Revisionen, nicht in der Welt-Ansicht.
- Beispiel zur Sichtbarkeit: Kennt nur die Spielerfigur ein Geheimnis und
  vergisst es, wird aus `player_known` `director_only`. Die Oberfläche zeigt
  weiterhin alles, sie filtert nicht danach.

## Aufbau

```text
Composite: ApproveWorldChanges                 (unverändert, für Start und Zug)
└── Composite: ApproveKnowledge
    ├── Leaf: ResolveKnowledge                 (aus ApproveKnowledge herausgelöst:
    │                                           Vorschlag → Figur und Fakt,
    │                                           für Lernen und Vergessen)
    └── Leaf: DeriveFactVisibility             (unverändert)
```

- `ApproveKnowledge` löst beide Listen auf, streicht Widersprüche, erzeugt
  `GrantKnowledge` und `ForgetKnowledge` und berechnet danach die Sichtbarkeit
  der betroffenen geheimen Fakten.
- Neue Domänenoperation `ForgetKnowledge(actor_id, fact_id, at)`; sie lehnt ab,
  wenn die Figur den Fakt nicht oder nicht mehr kennt (neuer `InvariantCode`).
- `GrantKnowledge` ersetzt einen vergessenen Eintrag; er steht danach hinter
  den übrigen, weil die Reihenfolge sagt, wer den Fakt zuerst kannte.
- `WorldState.active_knowledge` lässt Vergessenes weg. Darauf stützt sich die
  Kontextauswahl des Story-Prompts schon heute.
- `TurnChangeCandidate` bekommt den Bereich `forgotten_knowledge` mit demselben
  Typ `CandidateKnowledge`.

## Wiederverwendet

| Baustein | Verwendung |
|---|---|
| `CandidateKnowledge`, Schema von `learned_facts` | auch für Vergessen |
| `DeriveFactVisibility` | unverändert; zählt nur, wer den Fakt noch kennt |
| `fact_line` und die Wissenden dazu | auch im Weltausschnitt der Extraktion |
| `MergeExtractionParts`, `References`, `ReportChanges` | ein weiterer Bereich |
| Speichern, API, Welt-Ansicht, Zurückspulen | unverändert, keine Migration |

## Zusammenspiel mit dem Aufräumen (`TASK-096`)

- Vergessen zählt nicht als Benutzen: Ein Fakt, den eine Figur gerade vergisst,
  darf im selben Zug aufgeräumt werden. Ändert sich dabei seine Sichtbarkeit,
  bleibt er bis zum nächsten Durchgang.
- Vergessene stehen auch dort nicht mehr unter „wissen:“.
- Wird ein Fakt aufgeräumt, verschwindet auch sein vergessenes Wissen aus der
  Welt-Ansicht, wie jedes andere Wissen über ihn.

## Regeländerungen (vom Owner freigegeben am 2026-12-31)

1. `llm-integration` §6, Punkt „Extraction MAY state for a fact …“, erster
   Satz: "Extraction MAY state for a fact which characters know, learn, or
   forget it and whether the narration keeps it secret."
2. `story-turn` Regel 4, Ergänzung am Ende von „Knowledge“: "A character that
   forgets a fact keeps its entry, marked with the turn; from then on the entry
   does not count as knowledge and is in no prompt input. Learning the fact
   again makes the entry count from that turn. When one proposal lets a
   character both learn and forget the same fact, both are dropped."

## Tests

- Domäne: vergessen, doppelt oder ohne Wissen vergessen, erneut lernen,
  `active_knowledge`.
- Freigabe: jede Zeile der Tabelle oben; unbekannte Figur oder Fakt.
- Schema und Zusammenführen der Teile; Fakten-Teil fragt die neue Liste ab.
- Aufräumen: vergessener Fakt, mit und ohne Wechsel der Sichtbarkeit.
- Prompts: Vergessene fehlen in der Faktenzeile von Story und Extraktion.
- Durchgehend mit PostgreSQL (`test_knowledge_walkthrough.py` erweitern):
  lernen, vergessen, neu laden, erneut lernen, zurückspulen.

## Nicht Teil dieses Tasks

- Aufräumen von unwichtig Gewordenem (`TASK-096`).
- Vergessen oder Zurückholen von Hand in der Oberfläche.
- Alte Fakten verdichten; Umgang des Story-Prompts mit Geheimem (`TASK-080`).
- Mehrere Zeitspannen je Figur und Fakt.

## Risiken

- Das Modell verwechselt Vergessen mit Verschweigen oder Nichterwähnen. Dagegen
  stehen der enge Prompttext und das Verwerfen, wenn die Figur nichts wusste.
- Die letzten Züge und die Zusammenfassung enthalten das Vergessene weiter. Das
  Story-Modell kann die Figur deshalb trotzdem davon wissen lassen.
- Ein Fakt kann nur vergessen werden, wenn er im Weltausschnitt steht
  (höchstens 20 Fakten).
- Selbst geänderte Extraktions-Prompts fragen nicht danach, bis sie
  zurückgesetzt werden.

## Betroffene Dateien

- Domäne: `changes.py`, `world.py`, Fehlercodes
- Anwendung: `llm/turn_extraction.py`, `merge_extraction_parts.py`,
  `select_extraction_excerpt.py`, `story_prompt_sections.py`,
  `extraction_trace.py`, `proposal_trace.py`, `world_approval/`
  (`approve_knowledge.py`, neu `resolve_knowledge.py`,
  `build_approve_world_changes.py`)
- Infrastruktur: `openai_compatible/turn_extraction_wire.py`,
  `Backend/prompts/story.base/1.toml` (`worldstate_extraction`,
  `worldstate_extraction_facts`, `worldstate_extraction_opening`)
- Vergleichstool: Prompttexte unter `tools/extraction_bench/prompts/`
- Docs: Regeln oben, Interface-Docs, Kataloge, Techdocs
