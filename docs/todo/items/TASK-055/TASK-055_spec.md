# TASK-055 — Spezifikation: Zug-Extraktion in parallele Aufrufe teilen

## Ziel

Die Zug-Extraktion läuft in `N` gleichzeitigen Modellaufrufen statt in einem.
Sie soll schneller werden und jedem Aufruf eine engere Aufgabe geben. `N` ist
einstellbar (1 bis 3), Standard ist 3.

## Abgrenzung

- Nur die Zug-Extraktion. Die Initial-Extraktion bleibt unverändert.
- Keine neuen Extraktionsinhalte (kein Wissen, keine Ziele).
- Keine Einstellung in der Oberfläche.
- Freigabe (`ApproveWorldChanges`), Zusammenfassung und Commit bleiben
  unverändert.

## Aufteilung

| Teil | Frage | Bereiche des Kandidaten | Weltausschnitt |
|---|---|---|---|
| A Entitäten | Wer und was? | `new_entities`, `entity_updates`, `deactivated_entities` | `entities` |
| B Beziehungen | Wo und bei wem? | `added_links`, `removed_links`, `scene` | `scene`, `entities`, `relations` |
| C Fakten | Was gilt jetzt? | `added_facts`, `removed_facts` | `entities`, `facts` |

| `N` | Aufrufe |
|---|---|
| 1 | A+B+C: exakt das heutige Verhalten (Prompt, Schema, Ausschnitt) |
| 2 | A+B, C |
| 3 | A, B, C |

- Weitergabe, Ablegen und Ortswechsel bleiben Paare, weil beide Hälften in B
  liegen.
- Die Handles stammen aus **einer** Projektion und sind in allen Aufrufen
  dieselben. Ein Teil bekommt nur seine Abschnitte.
- Jeder Aufruf bekommt Erzählung und Sprache wie heute, nie die Spielereingabe
  (`story-turn` Regel 3).

## Verweise auf neue Entitäten

B und C kennen die neuen Entitäten aus A nicht, weil alle gleichzeitig laufen.

- Bei `N` > 1 nennt ein Teil ohne A eine neue Entität mit ihrem Namen aus der
  Erzählung, Bestehendes weiter nur mit Handle.
- Das Zusammenführen (ohne Modell) ersetzt den Namen durch die `local_ref` der
  neuen Entität aus A: Vergleich mit Name und Aliasen, ohne Groß-/Kleinschreibung
  und Randleerzeichen. Ein Handle hat Vorrang.
- Kein oder mehr als ein Treffer: Der Verweis bleibt unaufgelöst, und die
  Freigabe verwirft wie heute nur diesen Eintrag und seine Abhängigen.
- Ein Name, der eine bestehende Entität meint, wird nicht aufgelöst.

## Architekturänderungen (freigegeben und eingetragen)

1. `prompt-profile` Regel 4: Die Extraktion darf neben `worldstate_extraction`
   je Teil eine eigene Aufgabe nutzen; `extraction.combined` gilt für alle.
2. `llm-integration` §6: Bei geteilter Extraktion darf ein Aufruf eine neue
   Entität eines anderen Teils mit ihrem Namen nennen; die Application löst ihn
   beim Zusammenführen auf.

## Verträge und Ablauf

- `TurnExtractionRequest` bekommt ein typisiertes Feld für die gewünschten
  Bereiche. `TurnExtractionPort` und `TurnChangeCandidate` bleiben; nicht
  gefragte Bereiche sind leer.
- Die Adapter bauen das Antwortschema aus den gefragten Bereichen. Bereiche,
  die nicht gefragt sind, stehen nicht im Schema.
- `ExtractStoryTurnChanges` startet die Aufrufe gleichzeitig, wartet auf alle
  und führt sie in einem sichtbaren eigenen Schritt zusammen. Ergebnis wie
  heute: ein Kandidat mit einer Projektion.
- Der Log-Kontext (`run_id`, `input_id`) liegt in einer `ContextVar` und muss in
  die Threads mitgegeben werden.
- Die Adapter und der HTTP-Client müssen gleichzeitige Aufrufe vertragen; das
  ist bei der Umsetzung zu prüfen und zu testen.
- Modell, Temperatur und Token-Limit kommen für alle Teile aus
  `GenerationTask.EXTRACTION`.

## Fehler

- Scheitert ein Teil, wird er genau einmal wiederholt, die anderen nicht.
- Scheitert er wieder, scheitert der Zug wie heute. Nie wird mit einem Teil der
  Änderungen gespeichert.
- Logzeilen und Fehler nennen den Teil, ohne Story-Text.

## Einstellung

`Backend/configs/app.toml`: `[extraction]`, `parts = 3`. Fehlt der Wert, gilt 3.
Alles außer 1, 2 oder 3 verhindert den Start.

## Prompts

- Drei neue Aufgaben: `worldstate_extraction_entities`, `…_relations`,
  `…_facts`; `worldstate_extraction` bleibt für `N` = 1.
- Bei `N` = 2 werden die Texte von A und B aneinandergehängt.
- Die Regeln des heutigen Prompts werden auf die Teile verteilt, nicht neu
  erfunden. Der Relevanzfilter für Fakten steht in C, „nur Orte“ für `scene`
  in B, verbrauchte Gegenstände in A.
- Pflicht in `story.base/1.toml` und allen fünf Sätzen unter `sets/`; der Lader
  verlangt genau die bekannten Aufgaben (`infrastructure/llm/prompts.py`).
- Die Datenbank übernimmt neue Aufgaben beim Start. Eigene Änderungen am
  bisherigen Extraktions-Prompt wirken bei `N` > 1 nicht.

## Betroffene Dateien

- `application/extract_story_turn_changes.py`, neuer Schritt zum Zusammenführen
- `application/llm/turn_extraction.py`, `application/llm/prompt_selection.py`
- `application/story_prompt_sections.py` (Abschnitte je Teil)
- `infrastructure/llm/` (Schema und Adapter aller Anbieter, Paket-Lader)
- `api/app.py`, `api/config.py`, `configs/app.toml`, `prompts/story.base/`
- `tools/extraction_bench/`: Variante für die geteilte Extraktion
- Doku: Techdocs, Interface-Docs, Katalog

## Betrieb

LM Studio braucht „Max Concurrent Predictions“ ≥ 3 und genug Kontext für drei
Aufrufe zugleich. Sonst laufen die Aufrufe nacheinander oder brechen ab.

## Abnahme

1. `N` = 1 verhält sich wie heute (bestehende Tests unverändert grün).
2. Tests je `N`: Zahl der Aufrufe, Schema und Ausschnitt je Teil, Zusammenführen
   mit Treffer, ohne Treffer und mehrdeutig, Paare in B, Wiederholung, Abbruch
   ohne Speichern, Log-Kontext in den Threads.
3. Vergleich `N` = 1 gegen `N` = 3 auf gleichen Zügen mit dem Vergleichs-Tool:
   Dauer, Token, Änderungen je Bereich, verworfene Einträge. Danach entscheidet
   der Owner, ob 3 der Standard bleibt.

## Ausgangswerte

Messung 2026-12-21 (`gemma-4-e4b`, je 600 Ausgabe-Token): 3 parallele Aufrufe
sind 2,31-mal so schnell wie nacheinander; 600 Token auf 3 Aufrufe verteilt
sind 1,63-mal so schnell wie ein Aufruf. 4 Aufrufe waren langsamer als 3. Für
das Extraktionsmodell (`qwen3.6-35b`) ist nichts gemessen.
