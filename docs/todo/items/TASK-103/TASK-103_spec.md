# TASK-103 — Spec

## Was und warum

Die Extraktion spricht Vorhandenes über kurze Handles an (`e5`, `l2`, `f7`). Das
Antwortschema erlaubt dort heute jeden Text. Nennt das Modell ein Handle, das es
nicht gibt oder das zu einer anderen Art gehört, verwirft die Freigabe den
Eintrag. Künftig stehen in Feldern, in denen nur Vorhandenes gemeint sein kann,
genau die Handles dieses Aufrufs zur Auswahl.

## Erst messen, dann bauen

Im ausgewerteten Spiel (`TASK-083`) hätte das 4 von 20 verworfenen Einträgen
verhindert. Seitdem haben Register, `same_as` und die geteilte Extraktion die
Lage verändert. Deshalb steht vor der Umsetzung eine Messung am Testspiel des
Owners (Inhalts- und Analysedatei):

- Wie viele Einträge fielen mit `unknown_reference` weg, getrennt nach Bereich?
- Wie viele davon in den Feldern der Tabelle unten?

Vorgeschlagene Grenze: Sind es in den Feldern der Tabelle weniger als einer je
zehn Züge, wird der Task verworfen statt gebaut. Die Entscheidung trifft der
Owner.

## Felder mit Auswahl

| Feld | Erlaubt |
|---|---|
| `entity_updates[].handle` | alle Entitäten des Registers |
| `deactivated_entities[].handle` | nur Gegenstände |
| `removed_links[].handle` | gezeigte Beziehungen |
| `removed_facts[].handle`, `learned_facts[].handle` | gezeigte Fakten |
| `new_entities[].same_as` | alle Entitäten des Registers oder `null` |

- Kommt `TASK-142` vorher, gilt für `forgotten_facts[].handle` dasselbe wie für
  `learned_facts`.
- Gibt es für ein Feld nichts auszuwählen, fehlt der ganze Bereich im Schema
  (leere Auswahllisten sind ungültig); `same_as` erlaubt dann nur `null`. Bei
  der Eröffnung fallen so alle Bereiche zum Ändern und Entfernen weg.

## Beziehungen, Szene und Wissende (Kriterium 2)

Hier darf auch ein neuer Name stehen. Vorschlag: unverändert lassen.

- Zwei Felder je Verweis (Handle oder neuer Name) würden auch hier nur gültige
  Handles zulassen, kosten aber bei jeder Beziehung zusätzliche Ausgabe und
  schaffen neue Fehler: beide gefüllt oder beide leer.
- Handle oder freier Text in einem Feld schränkt nichts ein.

## Lesen der Antwort

Nur das gesendete Schema wird enger. Gelesen wird weiter nach dem heutigen,
offenen Modell, fehlende Bereiche gelten als leer. Hält sich ein Anbieter nicht
an die Auswahl, fällt also wie heute nur der einzelne Eintrag weg und nie die
ganze Antwort. Die Prüfung der Freigabe bleibt vollständig.

## Aufbau

- `TurnExtractionRequest` bekommt ein optionales Feld mit den erlaubten Handles
  je Art (`ExtractionHandles`). `ExtractStoryTurnChanges` füllt es aus der
  Projektion. Ohne das Feld entsteht das heutige Schema.
- Neues Modul `openai_compatible/wire_handles.py`: trägt die Auswahllisten in das
  fertige Schema ein und lässt leere Bereiche weg. `_WireRemoval` wird dafür je
  Bereich eine eigene Definition.
- Zwei Formate der Aufgabe `turn_extraction`: mit und ohne Auswahl. Welches ein
  Anbieter nutzt, steht wie bisher in `TaskFormats` und wird in `api/app.py`
  verdrahtet. Kein neuer Ablauf, kein zusätzlicher Aufruf.

## Anbieter (Kriterium 3)

- Auswahllisten nutzt das Schema schon heute (`kind`, `lifetime`), nur kürzer.
  Offen ist, ob jeder Anbieter Listen mit bis zu 100 Einträgen annimmt.
- LM Studio bekommt die Auswahl sofort. Groq und Gemini behalten das heutige
  Schema, bis die Probe mit dem Vergleichs-Tool gelungen ist.
- Die Proben brauchen das Modell und die Schlüssel des Owners.

## Messung danach (Kriterium 4)

Das Vergleichs-Tool bekommt eine Variante wie V4, aber ohne Auswahl, und zählt
unbekannte Verweise je Bereich. So laufen vorher und nachher auf denselben
Zügen. Zusätzlich vergleicht der Bericht die Zahl der Änderungen und Entfernungen,
weil ein erzwungenes Handle auch ein falsches sein kann.

## Wiederverwendet

| Baustein | Verwendung |
|---|---|
| `TurnExtractionProjection` (`*_handles`, `entity_shapes`) | Quelle der Listen und Arten |
| `TaskFormats`, `WireFormat` | Unterschied je Anbieter |
| `strict_json_schema` | unverändert |
| Vergleichs-Tool, Ursache `unknown_reference` | Messung |

## Regeländerungen

Keine. `llm-integration` §6 verlangt schon, Vorhandenes nur über Handles
anzusprechen.

## Tests

- Schema je Feld und Teil (1, 2 und 3 Aufrufe), Eröffnung, leere Arten.
- Antwort mit unbekanntem Handle, mit weggelassenem und mit zusätzlich
  geliefertem Bereich: Nur der Eintrag fällt.
- Ohne Auswahl entsteht genau das heutige Schema.

## Nicht Teil dieses Tasks

- Prompttexte, Freigabe, Auswahl in Beziehungen, Szene und Wissenden.
- Das Aufräumen (`world_tidy`); es verwirft unbekannte Kürzel einzeln.

## Risiken

- **Falsch statt unbekannt:** Will das Modell etwas ändern, das nicht in der
  Liste steht, muss es ein anderes Handle nehmen oder den Eintrag weglassen. Aus
  einem harmlos verworfenen Eintrag kann eine falsche Änderung werden.
- Das Schema ändert sich mit jedem Aufruf. Anbieter, die Schemas
  zwischenspeichern, können dadurch etwas langsamer antworten.

## Betroffene Dateien

- `application/llm/turn_extraction.py`, `extract_story_turn_changes.py`
- `openai_compatible/turn_extraction_wire.py`, neu `wire_handles.py`,
  `turn_extraction_adapter.py`, `api/app.py`
- `tools/extraction_bench/` (`variants.py`, `report.py`), Interface-Docs,
  Kataloge, Techdocs
