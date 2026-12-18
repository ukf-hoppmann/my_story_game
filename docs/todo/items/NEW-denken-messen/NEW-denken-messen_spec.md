# NEW-denken-messen — Spezifikation

## Ziel

Sichtbar machen, worüber und wie das Modell beim Denken grübelt, ohne den
Denktext zu speichern. Anlass: Die Zug-Extraktion denkt sich bis an die
Grenze von 8192 Token und kommt nicht zur Antwort (siehe
`NEW-extraktion-befunde`).

## Ort

- Neues Modul `Backend/src/story_game/infrastructure/llm/openai_compatible/reasoning_shape.py`
  (Scope `llm-integration`), aufgerufen im `OpenAiCompatibleClient`
  (`client.py`) direkt nach `_response_metrics`, **vor** `_parse_response`,
  damit es auch bei `finish_reason: length` und leerem Inhalt läuft.
- Schreibt nur in den Analysekanal (`LogChannel.ANALYSIS`, Level DEBUG), wie
  `request_shape.py`. Im Modus `prod` entsteht nichts.
- Denktext aus `message.reasoning_content`, sonst `message.reasoning`. Ohne
  Denktext keine Zeile.

## Zeile `llm.reasoning_shape`

| Feld | Bedeutung |
|---|---|
| `call_id` | Verknüpfung zu `llm.call`, `llm.request_shape` |
| `schema_name` | Name des angefragten Schemas oder `null` |
| `finish_reason` | wie geliefert |
| `chars`, `tokens` | Länge in Zeichen; `reasoning_tokens` aus `usage`, falls vorhanden |
| `paragraphs`, `sentences` | Anzahl Absätze (Leerzeilen) und Sätze |
| `repeated_sentences`, `repeated_share` | Sätze, deren normalisierte Form (klein, Leerraum zusammengefasst, nur über Hash verglichen) schon vorkam; Anteil 0–1 |
| `max_sentence_repeats` | wie oft der häufigste Satz vorkommt |
| `repeated_shingle_share` | Anteil wiederholter 8-Wort-Folgen (Hash), erkennt Schleifen auch ohne Satzgrenzen |
| `quarters` | je Viertel des Textes: `repeated_share` und Anzahl Handles, zeigt, ob das Modell gegen Ende im Kreis läuft |
| `schema_keys` | für jeden Eigenschaftsnamen aus dem angefragten JSON-Schema (rekursiv, z. B. `added_links`, `evidence`, `new_entities`): Anzahl Vorkommen im Denktext; nur Schlüssel mit Anzahl > 0 |
| `handles` | Anzahl Vorkommen von `e\d+`, `l\d+`, `f\d+` (je Art und gesamt) und Anzahl verschiedener Handles |
| `revision_markers` | Anzahl fester Wörter des Umdenkens aus einer Konstantenliste (z. B. `wait`, `but`, `actually`, `hmm`, `warte`, `aber`, `moment`, `doch`), nur die Gesamtzahl und je Wort |
| `json_drafts` | Anzahl `{` am Zeilenanfang bzw. Vorkommen des ersten Schema-Schlüssels in Anführungszeichen: ob das Modell Entwürfe der Antwort im Denken schreibt |

Regeln:
- Keine Wörter, Sätze oder Namen aus dem Denktext. Erlaubt sind nur Zahlen,
  Hashes, die Schlüssel des eigenen Schemas, die festen Marker-Wörter und
  Handles (sie stehen schon in `turn_projection`).
- Wiederholungen nur über Hashes vergleichen; Hashes selbst nicht loggen.

## Auswertung

`tools/llm_log_report` ergänzt je Aufruftyp (`schema_name`): Anzahl Zeilen,
Mittelwert von `chars`, `repeated_share`, `repeated_shingle_share`,
`revision_markers`, `json_drafts`, die fünf häufigsten `schema_keys` und den
Verlauf über die Viertel. Liest die Analysedatei zusätzlich zum Betriebslog
(Option mit Pfad, Default `Backend/logs/story-game.debug.jsonl`).

## Tests

- Einheitstests mit synthetischem Denktext: Zählung von Sätzen, Absätzen,
  Wiederholungen, Schleife nur im letzten Viertel, Schema-Schlüssel aus einem
  verschachtelten Schema, Handles, Marker, JSON-Entwurf.
- Client-Test: Antwort mit `finish_reason: length`, leerem `content` und
  Denktext erzeugt `llm.reasoning_shape` und weiter den `INCOMPLETE`-Fehler.
- Wächtertest: Denktext mit markanten Namen und Sätzen; keines davon steht
  in der Zeile.
- Test für den Report mit Beispielzeilen.

## Nicht Teil

- Keine Änderung an Prompts, Schema, Denkmodus oder Kontextgröße.
- Keine Fehlschlag-Zeile für den Zug selbst (bleibt `TASK-078`).
