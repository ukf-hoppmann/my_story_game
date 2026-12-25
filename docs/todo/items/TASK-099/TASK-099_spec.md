# TASK-099 — Spezifikation: Ausschnitt nach der Erzählung mit Register

## Ziel

Die Zug-Extraktion sieht jeden aktiven Eintrag mindestens mit Namen und die
Einzelheiten zu dem, was in der neuen Erzählung vorkommt. Verbindlich ist
`story-turn` Regel 3, dazu `llm-integration` §6.

## Ausgangslage

- `PlayStoryTurn` wählt den Ausschnitt vor der Erzählung
  (`SelectStoryTurnContext`) und gibt denselben an `ExtractStoryTurnChanges`.
  Im ausgewerteten Spiel fehlte dort gut die Hälfte der aktiven Einträge.
- `extraction_projection` (`story_prompt_sections.py`) rendert ihn mit Handles
  in den Abschnitten `scene`, `entities`, `relations`, `facts`. `_SECTIONS` in
  `extract_story_turn_changes.py` verteilt sie auf die Teilaufrufe.
- `ResolveMentionedEntities` findet nur ganze Namen. Beschreibende Namen aus
  Adjektiv und Hauptwort findet es wegen der Beugung nicht.

## Verhalten

**Auswahl:** neues `Leaf` `SelectExtractionExcerpt` in
`Backend/src/story_game/application/select_extraction_excerpt.py`. Eingabe: Welt,
gesteuerte Entitäten, neue Erzählung. Kein Modellaufruf, nie die Spielereingabe.

1. Ausgangspunkte: gesteuerte Entitäten, Schauplätze der Welt, in der Erzählung
   Genanntes (`ResolveMentionedEntities`, nur Erzählung), dazu Treffer über das
   Hauptwort (unten).
2. Direkte Nachbarn über `ExpandOneHop`.
3. Einzelheiten (volle Zeile) für 1 und 2, höchstens 15; Rang: gesteuert und
   Schauplatz, ganzer Name, Hauptwort, Nachbar.
4. Beziehungen: alle aktiven mit mindestens einem Ende unter den
   Ausgangspunkten.
5. Fakten: ohne Bezug oder mit Bezug auf einen Eintrag mit Einzelheiten,
   höchstens 20. Bei Kürzung bleiben die neuesten (der heutige Ausschnitt für
   die Erzählung behält die ältesten; hier wäre das falsch).
6. Register: alle aktiven Entitäten in Weltreihenfolge, höchstens 100. Bei
   Kürzung bleiben zuerst die aus 1 und 2, dann die neuesten. Beziehungen, deren
   Ende nicht im Register steht, entfallen.
7. `truncated`, sobald ein Limit etwas weglässt. Die Limits stehen als benannte
   Werte an einer Stelle.

**Hauptwort-Treffer:** eigene kleine Funktion, nur für diese Auswahl. Wörter mit
großem Anfangsbuchstaben und mindestens 4 Zeichen aus Label und Aliasen gegen
solche aus der Erzählung. Vorher eine Endung (`en`, `es`, `n`, `s`, `e`)
abschneiden, wenn mindestens 4 Zeichen bleiben. Treffer bei Gleichheit oder wenn
eines auf das andere endet (Zusammensetzung). Ein Treffer zu viel kostet nur
Text; über Gleichheit entscheidet diese Funktion nie.

**Darstellung:** `extraction_projection` bekommt den neuen Ausschnitt.

- Neuer Abschnitt `[register]`, eine Zeile je Eintrag:
  `e3 character Bertram | der Wirt; Wirt`. Bei Kürzung eine letzte Zeile, die
  sagt, dass weitere Einträge fehlen.
- `[entities]` nur noch für Einträge mit Einzelheiten. Handles `e…` gelten für
  das Register und überall sonst gleich.
- `world_state_text` und der Ausschnitt für die Erzählung bleiben unverändert.

| Aufruf | Abschnitte |
|---|---|
| Entitäten | `register`, `entities` |
| Beziehungen | `scene`, `register`, `relations` |
| Fakten | `register`, `facts` |
| ein gemeinsamer Aufruf | alle |

**Ablauf:** `ExtractStoryTurnChangesRequest` nimmt Welt und gesteuerte
Entitäten statt des vorigen Kontexts. `PlayStoryTurn` reicht sie durch, die
Verdrahtung bleibt in `api/app.py`.

**Analyselog:** `turn_projection` bekommt die Anzahl der Einträge mit
Einzelheiten; `entity_count` zählt das Register. Keine Namen.

**Prompts:** `worldstate_extraction` und die drei Teilprompts in
`Backend/prompts/story.base/1.toml` und allen `sets/*.toml`; die Texte sind dort
heute wortgleich und müssen es bleiben.

- `[register]` erklären: Dort steht alles, was es schon gibt. Vor jedem neuen
  Eintrag dort nachsehen und Vorhandenes über sein Handle ansprechen, auch wenn
  die Erzählung es anders nennt.
- „sofern noch nicht vorhanden“ und „der im Ausschnitt fehlt, weil er neu ist“
  auf das Register beziehen. Im gemeinsamen Prompt fehlt diese Einschränkung bei
  „Immer anlegen“; ergänzen.
- Kurz halten. Keine Figuren oder Gegenstände aus echten Spielen als Beispiel.

**Vergleichs-Tool:** `tools/extraction_bench` bleibt lauffähig.

- V0 und V4 nutzen den Weg des Spiels und damit den neuen Ausschnitt.
- V1 bis V3 bauen auf `extraction_projection` auf. V2 und V3 haben eine eigene
  Namensliste; der neue Abschnitt `[register]` darf dort nicht doppelt stehen.
- Alte Logs zeigen einen anderen Weltausschnitt; die Meldung dazu ist richtig
  und kein Fehler.

## Zuschnitt

Nicht ändern: `approve_world_changes.py`, `diagnostics.py` und die
Beschriftungen der Verwerfungsgründe (das ist `TASK-098`), das Antwortschema
(`TASK-100`).

## Tests

- Erst der Test, dann der Code. Neue Dateien unter `Backend/tests/application/`.
- Ein Gegenstand ohne Beziehung, den weder Eingabe noch vorige Erzählung nennen,
  steht im Register.
- Beschreibender Name („schwere, bronzefarbene Wandlampe“) wird über „Lampe“ in
  der Erzählung mit Einzelheiten gewählt.
- Jedes Limit: was bleibt, was fällt, `truncated`.
- Alle Teilaufrufe zeigen dieselben Handles und nur ihre Abschnitte.
- Der Text der Spielereingabe erreicht die Extraktion nicht.
- Prompt-Texte in allen Sätzen gleich.
- Vorhandene Tests von Extraktion, Freigabe, `PlayStoryTurn` und
  Vergleichs-Tool angepasst und grün.

## Dokumentation

`catalog-application.md`, `docs/development/interfaces/llm-integration.md`,
`docs/techdocs/architecture.md`, `docs/techdocs/operations/logging.md`,
`docs/tools/extraction-bench.md`, jeweils nur betroffene Stellen.

## Hinweis für den Betrieb

Prompts werden nur in eine leere Datenbank importiert. Mit einer vorhandenen
Datenbank laufen die alten Texte weiter.
