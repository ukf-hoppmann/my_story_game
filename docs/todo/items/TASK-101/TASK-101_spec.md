# TASK-101 — Spezifikation: Grundbeschreibung schützen, Zustände einzeln ändern

Freigegeben durch den Owner am 2026-12-25. Verbindlich ist `story-turn` Regel 4
(eingetragen für `TASK-101` und `TASK-102` zusammen) und `llm-integration` §6a.
Hier gehören dazu: momentane Zustände, unveränderte Beschreibung, einzelne
Zustände und die Meldung bereinigter Einträge. Der Rest gehört zu `TASK-102`.

## Ziel

Die Beschreibung sagt, wer oder was etwas ist, und bleibt stehen. Zustände sagen,
was anhält, und werden einzeln ergänzt oder beendet. Momentanes wird nicht
gespeichert; es steht ohnehin in den letzten Zügen, die der Erzähler bekommt.

## Ausgangslage

- `_WireEntityUpdate` (`turn_extraction_wire.py`) trägt `description` und die
  ganze Liste `conditions`. Beide ersetzen in `ApproveWorldChanges` den alten
  Stand. Was das Modell nicht noch einmal nennt, ist weg.
- `_WireCondition` hat `name` und `description`. Der Erzähler liest nur den
  Namen (`_entity_line` in `story_prompt_sections.py`); die Beschreibung lesen
  nur die Welt-Ansicht und das Szenenbild.
- Die Initial-Extraktion hat dieselbe Form (`initial_extraction_wire.py`).

## Verhalten

**Antwortschema der Zug-Extraktion**

- `entity_updates`: `handle`, `new_conditions`, `ended_conditions` (Namen
  vorhandener Zustände), `aliases`. Keine Beschreibung.
- Zustand (in `new_conditions` und in `conditions` neuer Entitäten): `name` als
  kurze Wortgruppe und `lifetime` mit `momentan` oder `anhaltend`. Kein eigener
  Beschreibungstext.
- Neue Entitäten behalten `description`.

**Antwortschema der Initial-Extraktion:** Zustände in derselben Form, sonst
unverändert.

**Vertrag:** `CandidateCondition` bekommt die Lebensdauer (Vorgabe: anhaltend)
und verliert den Text. `CandidateEntityUpdate` trägt `new_conditions` und
`ended_conditions` statt `description` und `conditions`. `Condition` in der
Domain bleibt unverändert, keine Migration.

**Freigabe**

- Momentane Zustände werden nicht gespeichert, bei Updates, neuen Entitäten und
  am Spielstart.
- Ein neuer Zustand, den es schon gibt, ändert nichts. Verglichen wird ohne
  Groß- und Kleinschreibung und Satzzeichen.
- Ein beendeter Zustand, den es nicht gibt, ändert nichts und wird gemeldet.
- Mehrere Updates derselben Entität wirken zusammen, nicht das letzte gewinnt.
- Ein Update, von dem nichts übrig bleibt, erzeugt keine Operation und zählt
  nicht als verworfen.
- Ein Zug ändert die Beschreibung einer vorhandenen Entität nie.

**Meldung:** Was aus einem Eintrag entfernt wurde, ohne ihn zu verwerfen, meldet
ein neues Ereignis „bereinigt“ mit Bereich, Position, Grund und Anzahl, ohne
Modelltext (Text im Inhaltslog). Gründe hier: `momentary_condition`,
`unknown_condition`. `TASK-102` nutzt es mit.

**Prompts** (`worldstate_extraction`, `worldstate_extraction_entities`,
`worldstate_initialization` in `1.toml` und allen `sets/*.toml`, wortgleich):

- Beschreibung: wer oder was es ist (Rolle, Aussehen, Wesen), nicht was es
  gerade tut. Sagt die Erzählung dazu nichts, leer lassen.
- Zustände: Einordnung mit Beispielen, etwa anhaltend „gebrochener Arm“,
  „gefesselt“; momentan „lächelt“, „lehnt am Tisch“. Im Zweifel momentan.
- `entity_updates` nur, wenn etwas Anhaltendes neu ist oder endet, nicht zur
  Wiederholung des Vorhandenen.

**Vergleichs-Tool:** V1 bis V3 nutzen dasselbe Schema; die Zeile zu
`entity_updates` in `prompts/v1.md` passt sich an.

## Risiken

- Schreibt das Modell bei einer neuen Entität doch eine Haltung in die
  Beschreibung, bleibt sie stehen. Deshalb gibt es für Momentanes ein eigenes
  Feld. Ob das reicht, zeigt das Testspiel; der Steckbrief (`TASK-105`) löst es
  grundsätzlich.
- Ordnet das Modell eine Verletzung als momentan ein, fehlt sie als Zustand.

## Tests

- Erst der Test, dann der Code.
- Eine Verletzung bleibt, wenn ein späteres Update sie nicht nennt; sie endet
  nur über `ended_conditions`.
- Momentaner Zustand bei Update, neuer Entität und am Spielstart; doppelter und
  unbekannter Zustand; zwei Updates derselben Entität; leeres Update.
- Schema: Felder, Pflicht, mit und ohne Belege. Die Wörter in Prompt und Schema
  stimmen überein, wie bei den Fakten.

## Messung (Kriterium 4)

- Vorher liegt vor: Entitäten-Aufruf im Spiel vom 2026-12-24 im Median 44 s und
  1.075 Token, der längste der drei parallelen Aufrufe.
- Nachher misst das Testspiel (`TASK-104`), weil LM Studio nur beim Owner läuft.

## Dokumentation

`llm-integration.md` (Interface), `catalog-application.md`, `domain-model.md`,
`docs/techdocs/operations/logging.md`, `docs/tools/extraction-bench.md`, jeweils
nur betroffene Stellen.
