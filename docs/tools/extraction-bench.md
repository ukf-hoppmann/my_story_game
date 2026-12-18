# Vergleichs-Tool für Extraktionsvarianten

`tools/extraction_bench/` (Aufruf `python -m tools.extraction_bench`, vom
Repository-Root) spielt gespeicherte Zug-Extraktionen gegen das lokale Modell
nach und schreibt textfreie Benchmarks. Damit lässt sich auf **gleicher
Eingabe** messen, welche Variante schneller ist und gleich gute Änderungen
liefert (Anlass: `TASK-083`, Spec: `STORY-020`).

Stand: Varianten **V0**, **V1** und **V2** (siehe [Varianten](#varianten)). V3
kommt als weiterer Eintrag der Registry in `variants.py` dazu; Messung,
Freigabe-Prüfung, Vergleich und Report bleiben.

Das Tool ändert weder Spielstände noch das Prompt-Paket. Die Datenbank wird nur
gelesen (schreibgeschützte Verbindung). Das Backend importiert das Tool nicht.

## Voraussetzungen

- Backend installiert: `cd Backend && pip install -e .`
- `STORY_GAME_POSTGRES_DSN` gesetzt (oder `--dsn`); Compose stellt Postgres auf
  Port `5433` bereit, z. B. `postgresql://story_game:story_game_dev@localhost:5433/story_game`.
- LM Studio läuft mit dem Extraktionsmodell. Die Basis-URL kommt aus
  `Backend/configs/llm.toml` (`host.docker.internal`); außerhalb von Docker ggf.
  `--lmstudio-url http://localhost:1234/v1`.
- **Nicht gleichzeitig spielen und messen:** LM Studio wird geteilt, die Zeiten
  würden verfälscht.
- Das Spiel läuft im Modus `debug`, damit Inhalts- und Analysedatei existieren
  (`Backend/logs/story-game.content.jsonl`, `…debug.jsonl`).

## Befehle

```bash
python -m tools.extraction_bench list                        # gespeicherte Züge
python -m tools.extraction_bench run --last 5 --variants V0,V1,V2 --repeat 2
python -m tools.extraction_bench run --last 5 --max-tokens 8192
python -m tools.extraction_bench report [--format markdown] [-o report.md]
```

- `list`: Zeit, Lauf, Eingabe, Länge der Erzählung, Basisrevision (aus dem Log
  oder „–“). Filter `--last N`, `--run-id`, `--input-id` (Anfang der ID genügt).
- `run`: je Zug × Variante × Wiederholung ein Modellaufruf. `--repeat N`
  (Standard 2), `--variants V0,…` (V0 läuft je Wiederholung zuerst und ist die
  Vergleichsbasis), `--max-tokens` überschreibt das Limit des Spiels. Modell,
  Temperatur und Limit kommen wie im Spiel aus den gespeicherten
  Modelleinstellungen (Datenbank) und `llm.toml`; Prompts aus dem Prompt-Katalog
  der Datenbank. Bereits gemessene Läufe (Zug, Variante, Wiederholung, Limit)
  werden übersprungen; Abbrechen (Strg+C) ist jederzeit möglich, geschriebene
  Läufe bleiben gültig.
- `report`: je Variante Läufe, Erfolgsquote, Mittelwert und Spannweite von
  Denk-Token und Dauer, Anteil angenommener Ergebnisse, Belege gefunden,
  Größe des Ausschnitts (voll/Namensliste, Namenstreffer), Änderungen je Bereich, Übereinstimmung mit V0 und mit dem Spiel, Referenz-Änderungen außerhalb des Ausschnitts, Ablehnungen;
  je Zug eine Zeile pro Variante. Läufe mit `--max-tokens` stehen getrennt
  (`V0 @8192`).

## Varianten

Alle Varianten sind ein Modellaufruf mit demselben Antwortschema `turn_changes`,
demselben Modell, derselben Temperatur und demselben Limit; Handles und Belege
folgen denselben Regeln. Es unterscheiden sich Ausschnitt und Vorgehensweise.

| ID | Weltausschnitt | Prompt |
|---|---|---|
| V0 | wie heute (Projektion des Spiels) | Aufgabe `worldstate_extraction` des Prompt-Pakets |
| V1 | wie V0 | [`prompts/v1.md`](../../tools/extraction_bench/prompts/v1.md): erst Ereignisse aus der Erzählung, dann nur dafür die Handles, dann die Antwort |
| V2 | zugeschnitten (unten) | V1 plus [`prompts/v2_zusatz.md`](../../tools/extraction_bench/prompts/v2_zusatz.md) |

V1 und V2 ersetzen nur den Aufgabentext. Die Prompt-Option `extraction.combined`
und die Direktiven des Pakets bleiben wie im Spiel. Die inhaltlichen Regeln
(Handles, `local_ref`, Beziehungsregeln, Bewegung, Fakten ersetzen, Belege
wörtlich) sind aus dem Spiel-Prompt übernommen; ein Test prüft die Kernsätze.
Geändert ist die Vorgehensweise: der neue Absatz „Vorgehen“ und der Satz, die
Zeilen des Ausschnitts nicht einzeln zu prüfen oder zu begründen.

### Zuschnitt von V2 (ohne Modell)

`excerpt.py` (`trim_excerpt`) wählt aus dem Ausschnitt des Spiels:

- **voll:** Spielerfigur(en), aktueller Ort (Szene), alle Entitäten, die
  `ResolveMentionedEntities` (nur die Erzählung, ganze Wörter, Labels und Aliase)
  nennt, deren direkte Beziehungen samt der Entität am anderen Ende (eine Stufe)
  und Tatsachen mit einer enthaltenen Entität als Subjekt (Tatsachen ohne Subjekt
  entfallen).
- **Namensliste:** alle übrigen Entitäten als `eN Name` im Abschnitt
  `[other_names]`, ohne Beschreibung, Beziehungen und Tatsachen.

Die Handles bleiben die der vollen Projektion (`e3` ist in jeder Variante
dieselbe Entität). Statt eine zweite Projektion zu bauen, behält das Tool die
fertigen Zeilen der Projektion des Spiels und lässt Nicht-Enthaltenes weg; nur
die Namensliste ist neu. Die Rückübersetzung und die Freigabe-Prüfung laufen
deshalb mit der vollen Projektion.

### Prompt V1 (`prompts/v1.md`)

```text
Prüfe den erzeugten Storytext gegen den bereitgestellten aktuellen WorldState
und schlage ausschließlich Änderungen vor, die in der Erzählung tatsächlich
beobachtbar sind. Die Erzählung ist der Goldstandard. Erfinde nichts aus Genre,
Ton oder typischer Fantasy-Logik und schreibe niemals kanonischen Zustand; alles
bleibt ein unbestätigter Vorschlag. Ändert ein Zug nichts, gib überall leere
Listen zurück.

Vorgehen, in dieser Reihenfolge:

1. Lies zuerst nur die Erzählung und sammle für dich knapp die beobachtbaren
   Ereignisse: wer tut was, wer bewegt sich wohin, wer nimmt oder verliert etwas,
   was entsteht neu, welche Beziehung oder Tatsache ändert sich. Ein Ereignis
   braucht eine Stelle in der Erzählung, die es zeigt.
2. Suche danach nur für diese Ereignisse die betroffenen Einträge im
   Weltausschnitt (Handles) und bestimme die Art der Änderung (neu, ändern,
   Beziehung hinzufügen oder entfernen, Tatsache hinzufügen oder entfernen,
   Szene).
3. Schreibe dann die Antwort.

Gehe den Weltausschnitt nicht Zeile für Zeile durch. Einträge, die die
Erzählung nicht berührt, prüfst und begründest du nicht einzeln; sie bleiben
unverändert und kommen in der Antwort nicht vor.

Bestehende Objekte sprichst du ausschließlich über die Handles an, die im
Weltausschnitt vor jeder Zeile stehen: e für Entitäten, l für Beziehungen, f
für Tatsachen. Erfinde keine Handles und verwende nur solche, die im Ausschnitt
wirklich vorkommen. Für etwas neu Entstandenes vergibst du in new_entities eine
eigene kurze local_ref, die sich von allen Handles unterscheidet. In
source_ref, target_ref, subject_ref und in jedem Eintrag von scene steht
jeweils genau eine einzelne Referenz, entweder ein Handle oder eine local_ref;
kombiniere niemals mehrere.

Bewegt sich jemand, entferne die alte located_in-Beziehung über
removed_links und lege die neue in added_links an. Eine Entität besitzt
immer nur einen aktuellen Aufenthaltsort. Gilt eine Tatsache nach dem Zug nicht
mehr, entferne sie über removed_facts, statt eine widersprechende
danebenzustellen. entity_updates ändert nur Beschreibung, Zustände oder Aliase;
Art und Bezeichnung einer bestehenden Entität bleiben unverändert.

Beziehungsregeln: located_in zeigt immer auf eine location, für verschachtelte
Orte ebenfalls located_in und niemals contains. possesses beginnt bei einem
Charakter und zeigt auf ein item. contains darf nicht auf eine location zeigen.
member_of zeigt auf eine faction. knows verbindet zwei Charaktere.

Verlangt das Schema zu einer Änderung ein evidence-Feld, zitiere dort wörtlich
die Stelle der Erzählung, die diese Änderung zeigt. Gib den Wortlaut exakt
wieder, formuliere ihn nicht um und erfinde ihn nicht. Findest du keine Stelle,
die eine Änderung belegt, gehört die Änderung nicht in den Vorschlag.

Weltregeln, Ziele und Wissen gehören nicht in diese Extraktion.
```

### Zusatz V2 (`prompts/v2_zusatz.md`, wird an V1 angehängt)

```text
Der Weltausschnitt ist zugeschnitten: Volle Einträge stehen nur für die
Spielerfigur, den aktuellen Ort, die in der Erzählung genannten Einträge und
deren direkte Beziehungen. Alle übrigen Entitäten stehen im Abschnitt
[other_names] nur mit Handle und Name; sie sind gültige Handles, du kennst von
ihnen aber nichts weiter. Nutze sie nur, wenn die Erzählung sie eindeutig
betrifft.
```

## Eingabe und Basisrevision

Erzählung, Weltausschnitt-Text, `run_id` und `input_id` kommen aus den
Einträgen `extract_story_turn_changes.request` der Inhaltsdatei (rotierte
Dateien eingeschlossen). Die Basisrevision steht in der Analysezeile
desselben Zugs (`base_revision`, siehe [Logging](../techdocs/operations/logging.md)).
Fehlt sie (ältere Züge), nimmt das Tool die jüngste Revision des Laufs vor dem
Zeitpunkt des Eintrags; der Report markiert das mit `*`. Zur Kontrolle vergleicht
das Tool den nachgebauten Weltausschnitt mit dem im Log (`world_matches_log`).

Kontext und Projektion baut das Tool mit den Klassen des Spiels
(`SelectStoryTurnContext`, `extraction_projection`, Prompt-Auflösung,
`build_request`/`parse_response` des Wire-Schemas) aus der Welt der Revision,
der gespeicherten Spielereingabe und den gesteuerten Figuren des Mitglieds.

## Dateien

`Backend/logs/bench/bench.jsonl` (Pfad: `--bench`) – eine Zeile je Lauf, **nie
Text**; `bench.content.jsonl` daneben – Prompts, Antworten, Denken, verknüpft
über `bench_id`. Beide sind lokal und nicht im Repository.

Felder von `bench.jsonl`:

| Feld | Inhalt |
|---|---|
| `bench_id`, `session`, `timestamp` | Lauf-ID (Verknüpfung zur Inhaltsdatei), Aufruf von `run`, Zeit |
| `run_id`, `input_id`, `source_content_id` | der Zug (und der Eintrag in der Inhaltsdatei des Spiels) |
| `variant`, `repeat`, `limit_override` | Variante, Wiederholung, Wert von `--max-tokens` (`null` = wie im Spiel) |
| `generation` | `provider`, `model`, `temperature`, `max_tokens` (wirksam) |
| `turn` | `narration_chars`, `base_revision`, `base_revision_estimated`, `world_matches_log`, `game_reference` (Zug im Spiel festgeschrieben) |
| `excerpt` | `entities`, `links`, `facts` (voll im Ausschnitt), `name_list` (nur als Name; nur V2), `truncated`, `name_hits` (Namenstreffer in der Erzählung) |
| `calls` | je Modellaufruf: `step`, `duration_s`, `prompt_tokens`, `completion_tokens`, `reasoning_tokens`, `finish_reason`, `error_kind`, `http_status`, `reasoning` (Messung wie `llm.reasoning_shape`) |
| `duration_s` | Summe der Aufrufe |
| `result` | `valid`, `error`, `changes_by_area`, `evidence` (`items`, `with_evidence`, `found`), `approved`, `rejection` (Code der Freigabe-Prüfung) |
| `agreement` | `with_v0`, `with_game` (je `same`, `only_variant`, `only_reference`), `reference_outside_excerpt` (Referenz-Änderungen mit Handles, die die Variante nicht voll sah; bei V2 zählen Namenslisten-Einträge dazu) |
| `changes` | die Änderungen als Tupel `[Bereich, Art, [Handles], neu]` |

Beispielzeile (synthetisch, gekürzt):

```json
{"event": "bench.run", "bench_id": "c3f4de23051d41e580f2784a3e06154e", "run_id": "1111…", "input_id": "2222…", "variant": "V0", "repeat": 1, "limit_override": null, "generation": {"provider": "lmstudio", "model": "fake-model", "temperature": 0.3, "max_tokens": 8192}, "turn": {"narration_chars": 63, "base_revision": 1, "base_revision_estimated": false, "world_matches_log": true, "game_reference": true}, "excerpt": {"entities": 5, "links": 3, "facts": 1, "truncated": false, "name_hits": 2, "name_list": 0}, "calls": [{"step": "extraction", "duration_s": 0.0, "prompt_tokens": 1800, "completion_tokens": 900, "reasoning_tokens": 700, "finish_reason": "stop", "error_kind": null, "http_status": 200}], "duration_s": 0.0, "result": {"valid": true, "error": null, "changes_by_area": {"new_entities": 1, "added_links": 1}, "evidence": {"items": 2, "with_evidence": 2, "found": 2}, "approved": true, "rejection": null}, "agreement": {"with_v0": null, "with_game": {"same": 2, "only_variant": 0, "only_reference": 0}, "reference_outside_excerpt": 0}, "changes": [["new_entities", "item", [], true], ["added_links", "possesses", ["e1", "+item"], true]]}
```

## Übereinstimmung ohne Text

Eine Änderung ist ein Tupel aus Bereich, Art (Entitäts- bzw. Beziehungsart),
Handles und „neu“. Neue Einträge heißen `+<Art>`, Einträge außerhalb der
Projektion `x<Kürzel>`. Verglichen wird als Mehrfachmenge. Der Vorschlag ist das
Modellergebnis; die **Referenz „Spiel“** ist der Unterschied zwischen der Welt
der Basisrevision und der Folgerevision des festgeschriebenen Zugs (die
freigegebenen Änderungen selbst werden nicht gespeichert). Ohne festgeschriebenen
Zug ist `with_game` leer. Eine wiederholte, unveränderte Szene zählt nicht als
Änderung. Grenzen: Texte von Fakten und Beschreibungen werden nicht verglichen,
und eine Aktualisierung, die nichts ändert, erscheint nur im Vorschlag.

## Tests

`python -m pytest tools/tests -q` (Doppel für Modell und Snapshot-Leser, kein
echtes Modell, keine echte Datenbank; Wächtertest: keine Texte in `bench.jsonl`).
