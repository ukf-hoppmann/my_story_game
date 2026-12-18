# NEW-extraktion-vergleich — Spezifikation

## Ziel

Auf **gleicher Eingabe** messen, welche Extraktionsvariante schneller ist und
gleich gute Änderungen liefert. Anlass und Befunde: `TASK-083` (Extraktion
denkt 12–13 Tausend Token, 9–10 min je Zug; das Modell arbeitet den ganzen
Weltausschnitt Zeile für Zeile ab).

## Abgrenzung

- Eigenständiges Tool unter `tools/` (z. B. `tools/extraction_bench/`). Es darf
  Klassen des Backends nutzen (Domäne, Namenserkennung
  `ResolveMentionedEntities`, Projektion, Wire-Schema, OpenAI-kompatibler
  Client, Freigabe-Prüfung, Snapshot-Reader); das Backend importiert das Tool
  nicht.
- Läuft getrennt vom Spiel, auf dem Rechner des Owners, gegen LM Studio und
  die Spieldatenbank (nur lesend). Es ändert weder Spielstände noch das
  Prompt-Paket des Spiels. Hinweis: LM Studio wird geteilt; nicht gleichzeitig
  spielen und messen, sonst verfälschen sich die Zeiten.
- Die Varianten-Prompts liegen im Tool, nicht im Prompt-Paket `story.base`.
  Keine Architekturänderung in dieser Story; ein Umschalter im Spiel kommt erst
  nach der Entscheidung (Architektur `prompt-profile` Regel 4 braucht dann eine
  Änderung mit Freigabe).

## Eingabe: gespeicherte Züge

- Aus der Inhaltsdatei `story-game.content.jsonl`: Einträge
  `extract_story_turn_changes.request` (Erzählung, Weltausschnitt als Text) mit
  `run_id` und `input_id`.
- Die strukturierte Welt (Entitäten mit Aliasen, Beziehungen, Fakten) kommt
  aus der Datenbank: Revisionen sind unveränderlich gespeichert und über
  `run_id` und Revision lesbar (`PostgresSnapshotReader`).
- Dafür braucht der Zug seine **Basisrevision** im Log. Kleine Ergänzung im
  Backend: Die Analysezeile `extract_story_turn_changes.request` (oder
  `play_story_turn.start`) trägt `base_revision` (Zahl, textfrei). Für ältere
  Züge ohne dieses Feld: die jüngste Revision des Laufs vor dem Zeitpunkt des
  Eintrags, im Report als „geschätzt“ markiert.
- Zugriff auf die DB über `STORY_GAME_POSTGRES_DSN` (Compose stellt Postgres
  auf Port `5433` bereit).

## Varianten

| ID | Weltausschnitt | Aufgabe | Aufrufe |
|---|---|---|---|
| V0 | wie heute (Projektion des Spiels) | heutiger Prompt `worldstate_extraction` | 1 |
| V1 | wie heute | umgedreht: erst Ereignisse aus der Erzählung, dann Handles zuordnen, dann Antwort | 1 |
| V2 | zugeschnitten: Spielerfigur, aktueller Ort, per Namenserkennung genannte Einträge, deren direkte Beziehungen samt Ziel, Fakten nur zu diesen; übrige Einträge als Namensliste (Handle, Name) | wie V1 | 1 |
| V3 | Schritt 1 nur Register (Handle, Name, Aliase je Zeile); danach volle Einträge nur für die von Schritt 1 genannten Handles plus Treffer der Namenserkennung, Spielerfigur, Ort | Schritt 1: Ereignisse mit Handles; Schritt 2: Änderungen | 2 |

- Alle Varianten liefern dasselbe Antwortschema wie heute (`turn_changes`),
  damit sie vergleichbar und später übernehmbar sind. V3 Schritt 1 hat ein
  eigenes kleines Schema (Ereignisse mit Handles).
- Gleiches Modell, gleiche Temperatur und gleiches Token-Limit wie im Spiel
  (aus `llm.toml`), Denkmodus an. Limit als Option, um auch „mit 8192“ zu
  messen.
- Jede Variante je Zug mehrfach (Option `--repeat N`, Standard 2), weil die
  Antworten streuen.

## Benchmarks (textfrei, eigene Datei)

Je Lauf (Zug × Variante × Wiederholung) eine JSON-Zeile in
`Backend/logs/bench/bench.jsonl` (Pfad als Option):

- Zug: `run_id`, `input_id`, `base_revision` (geschätzt ja/nein), Länge der
  Erzählung, Anzahl Einträge im Weltausschnitt (Entitäten, Beziehungen,
  Fakten) je Variante, Anzahl Namenstreffer.
- Je Modellaufruf: Prompt-, Antwort- und Denk-Token, Dauer, `finish_reason`,
  Fehlerart; dazu die Messung des Denkens wie `llm.reasoning_shape`.
- Ergebnis: gültig ja/nein, Änderungen je Bereich, Belege in der Erzählung
  gefunden (Anteil), Ergebnis der Domänenprüfung der Freigabe (angenommen,
  verworfen mit Code).
- Übereinstimmung ohne Text: Änderungen als Tupel (Bereich, Art, Handles, neu
  ja/nein) verglichen mit V0 derselben Wiederholung und mit den tatsächlich im
  Spiel freigegebenen Änderungen, falls vorhanden; Kennzahlen gleich,
  nur in Variante, nur in Referenz.
- V2/V3: ob die Variante etwas außerhalb ihres Ausschnitts gebraucht hätte
  (Referenz nennt Handles, die im Ausschnitt fehlen).

Getrennt davon `Backend/logs/bench/bench.content.jsonl` mit Prompts und
Antworten, verknüpft über eine Lauf-ID (gleiches Zwei-Dateien-Prinzip wie im
Spiel). Beide Dateien sind lokal und nicht im Repository.

## Report

`python -m tools.extraction_bench report` (oder eigener Befehl): je Variante
Mittelwert und Spannweite von Denk-Token und Dauer, Erfolgsquote (auch bei
8192), Änderungen je Bereich, Übereinstimmung mit V0 und Spiel, Ablehnungen;
je Zug eine Zeile pro Variante. Ausgabe als Text und optional Markdown.

## Bedienung

```bash
python -m tools.extraction_bench list                     # gespeicherte Züge
python -m tools.extraction_bench run --last 5 --variants V0,V1,V2,V3 --repeat 2
python -m tools.extraction_bench report
```

Optional Aufruf über den Story-Starter. Abbrechen jederzeit; bereits
geschriebene Läufe bleiben gültig, ein erneuter `run` überspringt fertige.

## Tests

- Laden eines Zugs aus Inhaltsdatei und einer Test-Welt (ohne echte DB, mit
  Doppel für den Snapshot-Leser).
- Zuschnitt V2 und Register V3 aus einer Test-Welt (welche Einträge, welche
  Namensliste).
- Übereinstimmungs-Tupel und Vergleich.
- Ein Durchlauf aller Varianten mit einem Modell-Doppel; Benchmarks enthalten
  keinen Text (Wächtertest).
- Report aus Beispielzeilen.

## Aufteilung (Vorschlag)

1. Basisrevision ins Analyse-Log; Tool-Gerüst mit Laden, V0, Benchmarks und
   Report.
2. Varianten V1 und V2.
3. Variante V3 (zweistufig).
4. Messung durch den Owner, Auswertung, Entscheidung.
