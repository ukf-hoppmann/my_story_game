# Logging und Diagnose

Die Anwendung schreibt Logs nach stdout und — sofern konfiguriert — in eine
rotierende Datei. Die zentrale Konfiguration liegt in
[`Backend/configs/app.toml`](../../../Backend/configs/app.toml) unter `[logging]`.

## Profile

Der Logmodus wählt das Profil, nicht das Level. Das Level filtert nur
innerhalb eines Kanals.

| Kanal | Inhalt | `prod` | `debug` |
|---|---|---|---|
| Betrieb | typisierte Ereignisse (`llm.call`, `proposal_*`, `model_call_failed`, …) und Fremd-Logs (uvicorn, httpx ab WARNING) | stdout (JSON) und `logs/story-game.log` | stdout (lesbare Konsole) und `logs/story-game.log` (JSON) |
| Analyse | IDs, Zähler, Typen, Codes, Längen; **kein** Prompt-, Story- oder Modelltext, keine Namen | – (verworfen) | `logs/story-game.debug.jsonl` |
| Inhalt | Prompts, Roh-Antworten, Prosa, Spielereingabe, Weltprojektion, Namen | – (verworfen) | `logs/story-game.content.jsonl` |

`debug` ist ausdrücklich für lokale Untersuchung gedacht und darf nicht gegen
eine reale spielerbezogene Umgebung verwendet werden. Im Modus `debug` gilt
immer die Stufe `DEBUG`; `level` wirkt nur in `prod`.

Analyse- und Inhaltsdatei sind über die `content_id` verknüpft: Jeder Eintrag
der Inhaltsdatei trägt eine `content_id`, die Analysezeilen verweisen im Feld
`content` darauf. Beide Dateien tragen dieselben Korrelationsfelder
(`run_id`, `input_id`, `request_id`, `call_id`). Alle Dateien sind JSON-Zeilen
ohne Farbcodes.

Die aktuelle Repository-Konfiguration steht bewusst auf `mode = "debug"`.
Für einen sicheren normalen Lauf muss sie auf `prod` gesetzt oder per
Umgebungsvariable überschrieben werden:

```bash
export STORY_GAME_LOG_MODE=prod
export STORY_GAME_LOG_LEVEL=INFO
```

Umgebungsvariablen überschreiben die TOML-Datei; diese überschreibt den
Hardcoded-Default.

## Aufbau (Baukasten)

Der Logger liegt unter `Backend/src/story_game/utils/logging/` (Architekturregel 11):

- `log_context`: bindet IDs für die Dauer eines Vorgangs (`request_id` je HTTP-Anfrage, `run_id`/`input_id` je Zug).
- `JsonlFileSink`: schreibt je Eintrag eine JSON-Zeile in eine rotierende Datei. Dieselbe Klasse dient für alle drei Dateien, nur mit anderen Parametern. `StdoutSink` schreibt JSON oder Konsole.
- `LogRouter`: ordnet jedem Kanal seine Schreiber zu, ergänzt `event`, `level`, `timestamp` und die Kontext-IDs. Ein Kanal ohne Schreiber verwirft seine Einträge.
- `build_log_router(settings)`: steckt das Profil aus diesen Bausteinen zusammen.

Die Application kennt nur den Port `DiagnosticsLog` mit `record` (Betrieb),
`trace` (Analyse, nur sichere Werte; ein normaler Text ist ein
Programmierfehler) und `content` (Inhalt, liefert die `content_id`). Der
Adapter `RouterDiagnosticsLog` verbindet ihn mit dem Router. Der
OpenAI-kompatible Client, die Provider-Adapter und `wire_link` bekommen
denselben Router per Konstruktor. Im Code gibt es keine Abfrage, ob `debug`
aktiv ist.

## LLM-Ereignisse im Profil `prod`

Jeder Modellaufruf über einen OpenAI-kompatiblen Provider-Client (LM Studio,
Groq, Gemini) erzeugt eine Logzeile. Sie enthält nur Größen, Zähler und den
Fehlertext des Providers, **nie** Prompts, Story- oder Modelltext, auch keinen
Auszug. Läuft der Aufruf in einem Hintergrund-Zug, tragen alle Zeilen
zusätzlich `run_id` und `input_id`.

## Korrelations-IDs

Mit diesen Feldern lassen sich Zeilen einem Zug, einer Anfrage und einem
Modellaufruf zuordnen. Fehlt ein Wert, fehlt das Feld; es steht nie als `null`
da und überschreibt keinen Kontextwert.

| Feld | Gilt für | Vergabe |
|---|---|---|
| `run_id`, `input_id` | alle Zeilen eines Hintergrund-Zugs (Modellaufrufe, Diagnoseereignisse) | der Zug-Worker bindet sie für die Dauer des Zugs |
| `request_id` | alle Zeilen innerhalb einer HTTP-Anfrage, z. B. beim Spielstart (Vorschlag, Eröffnung und Extraktion), der keinen Run hat | die Middleware `RequestContextMiddleware` vergibt je Anfrage eine neue ID |
| `call_id` | `llm.call` und `llm.response_invalid` desselben Modellaufrufs (auch bei Fehlern des Aufrufs) | der OpenAI-kompatible Client vergibt sie je `complete()`; die Zeilen `openai_compatible.request`, `openai_compatible.raw_response` (Inhalt: Roh-Request und -Antwort; Analyse: nur Verweis, Größen) und `openai_compatible.transport_error` (Analyse) tragen sie ebenfalls |

Die Zeile `openai_compatible.link_quantity_dropped` (ein Modell hat eine Menge an eine Relation ohne Mengenbezug geschrieben, der Wert wird verworfen) trägt die `call_id` des Aufrufs und statt der Referenzen nur deren Form: `source_ref_shape`, `target_ref_shape` (Werte wie bei `ref_shape`, siehe unten), außerdem `kind` und `quantity`.

| Ereignis | Stufe | Wann | Wichtige Felder |
|---|---|---|---|
| `llm.call` | INFO bei Erfolg, WARNING bei Fehler | nach jedem Aufruf | `call_id`, `call_type` (Schemaname, z. B. `story_generation`, sonst `unstructured`), `model`, `duration_ms`, `http_status`, `finish_reason`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `reasoning_tokens`, `content_chars`, `reasoning_chars`, `result` (`ok`/`error`), `error_kind`; bei HTTP ≥ 400 zusätzlich `provider_error` (Fehlertext des Providers, auf 500 Zeichen gekürzt) |
| `llm.response_invalid` | WARNING | der Aufruf lieferte Text, den der Adapter verwarf (alle Aufgaben, auch Bildprompts; diese mit `call_type` `unstructured`) | `call_id`, `call_type`, `model`, `error_class`, `chars`, `first_char`/`last_char` (Zeichenklasse, z. B. `open_brace`, `angle`, `backtick`, `letter`), `think_open_tags`, `think_close_tags`, `code_fences`, `json_error` + `json_error_pos` + `json_length` (nur Fehlerart und Position), `keys_present`/`keys_missing`/`keys_extra` (Schlüsselnamen der obersten Ebene, Extras gekürzt), `field_sizes` (Länge bzw. Anzahl Einträge je Schemafeld), `validation_errors` (nur Feldpfad und Fehlertyp, keine Werte) |

Ein Abschneiden am Ausgabelimit (`finish_reason=length`) wird als
`error_kind=incomplete` gemeldet, auch wenn `content` leer ist, weil das Modell
noch nachgedacht hat (`reasoning_chars` > 0). Eine leere Antwort ohne Abbruch
bleibt `invalid_response`.

Beispielzeilen (Auszug):

```json
{"event": "llm.call", "call_type": "story_generation", "model": "qwen4", "duration_ms": 84210, "result": "ok", "error_kind": null, "http_status": 200, "finish_reason": "stop", "prompt_tokens": 900, "completion_tokens": 120, "total_tokens": 1020, "reasoning_tokens": 60, "content_chars": 46, "reasoning_chars": 3, "run_id": "…", "input_id": "…", "level": "info"}
{"event": "llm.call", "call_type": "story_generation", "model": "qwen4", "duration_ms": 120004, "result": "error", "error_kind": "incomplete", "http_status": 200, "finish_reason": "length", "completion_tokens": 1600, "content_chars": 0, "reasoning_chars": 1600, "level": "warning"}
{"event": "llm.response_invalid", "call_type": "story_generation", "model": "qwen4", "error_class": "ValidationError", "chars": 34, "first_char": "angle", "last_char": "close_brace", "think_open_tags": 1, "think_close_tags": 1, "code_fences": 0, "json_error": "Expecting value", "json_error_pos": 0, "json_length": 34, "level": "warning"}
```

### Auswertung

Das Skript [`tools/llm_log_report.py`](../../../tools/llm_log_report.py) liest
`story-game.log` samt rotierten Dateien (`.1`, `.2`, …) und fasst je Aufruf-Typ
und Modell zusammen: Anzahl Aufrufe, Fehlschläge nach Art, ungültige
Antworten, mittlere und maximale Dauer, mittlere Token (Prompt, Antwort,
Reasoning). Start im Repository-Root:

```bash
python -m tools.llm_log_report                      # Backend/logs/story-game.log
python -m tools.llm_log_report pfad/zur/story-game.log
python -m tools.llm_log_report --analysis pfad/zur/story-game.debug.jsonl
```

Zusätzlich liest das Skript die Analysedatei (Option `--analysis`, Standard
`Backend/logs/story-game.debug.jsonl`, rotierte Dateien wie beim Betriebslog)
und fasst `llm.reasoning_shape` je `schema_name` zusammen: Anzahl Zeilen,
Mittelwerte von `chars`, `repeated_share`, `repeated_shingle_share`,
`revision_markers` und `json_drafts`, die fünf häufigsten Schema-Schlüssel und
den Verlauf von Wiederholungsanteil und Handles über die vier Viertel. Fehlt
die Analysedatei (Modus `prod`), entfällt dieser Teil.

Zeilen eines einzelnen Zugs findet man über `run_id`/`input_id` (z. B. mit
`grep <input_id> Backend/logs/story-game.log`), die Zeilen eines einzelnen
Modellaufrufs über `call_id`.

### Inhaltsdatei lesbar anzeigen

Das Skript [`tools/content_log_view.py`](../../../tools/content_log_view.py)
macht `story-game.content.jsonl` (samt rotierten Dateien, älteste zuerst) für
Menschen lesbar: je Eintrag ein Kopf mit Zeit, Art und IDs, Prompt-Nachrichten
nach Rolle mit echten Zeilenumbrüchen, Rohantworten ausgepackt und eingerückt,
Reasoning und Usage als eigene Abschnitte. Kaputte Zeilen werden mit „Zeile N:
kein JSON“ auf stderr gemeldet und übersprungen; fehlt die Datei, endet das Tool
mit Exitcode 2. Start im Repository-Root:

```bash
python -m tools.content_log_view                          # alles, Terminal
python -m tools.content_log_view --list --run-id <id>     # Übersicht, eine Zeile je Eintrag
python -m tools.content_log_view --call-id <id> --schema  # ein Modellaufruf inkl. JSON-Schema
python -m tools.content_log_view --kind story --last 5 --max-chars 2000
python -m tools.content_log_view --format markdown -o auszug.md --run-id <id>
```

Filter: `--run-id`, `--call-id`, `--input-id`, `--request-id`, `--content-id`
(exakt), `--kind` (Teilstring, mehrfach), `--last N`. Das Tool liest nur; das
Backend importiert es nicht.

**Hinweis:** Die Ausgabe enthält Prompts und Story-Texte. Sie ist nur für den
Eigentümer gedacht und soll nicht weitergegeben werden.

### Zugnummer und Spielname

Die Zeile `play_story_turn.start` (Analyse) trägt `turn_number`: die laufende
Nummer des Zugs, den die Eingabe erzeugt (`current_turn_sequence + 1`), als
einfache Zahl. Sie ist keine Namens- oder Textangabe und darf in jeder Datei
stehen. Im Log-Kontext liegt sie nicht, weil die Application `utils.logging`
nicht importieren darf (Architektur Regel 11).

Der Spielname (`GameRun.name`, vom Spieler oder Modell geschrieben) steht
**nur** in der Inhaltsdatei, als eigener Eintrag `game_run.name` mit den Feldern
`run_id` und `name`. Er entsteht je Zugstart (`PlayStoryTurn`), beim Bestätigen
des Spielstarts (`ConfirmGameRunProposal`, dort mit `request_id`) und bei jeder
Szenenbild-Anfrage (`RequestSceneImage`). Betriebslog und Analysedatei tragen
ihn nie; der Log-Viewer ordnet ihn über `run_id` zu.

## Analysezeilen (nur Modus `debug`)

Diese Zeilen stehen in `logs/story-game.debug.jsonl`. Sie tragen nur IDs,
Zähler, Längen, Enums, Handles (`e3`, `l5`, `f13`) und kurze Hashes, **nie**
Prompt-, Story- oder Modelltext, keine Namen und keine Referenzwerte. Hashes
sind die ersten 12 Hex-Zeichen des SHA-256 und stehen nur für ganze Nachrichten
bzw. das Schema, nie für Namen. Die Token-Schätzung ist Zeichen / 4, aufgerundet.

| Zeile | Quelle | Felder |
|---|---|---|
| `llm.request_shape` | Client, je Aufruf | `call_id`, `model`, `temperature`, `max_tokens`, `schema_name`, `schema_hash`, `messages` (je Nachricht `role`, `chars`, `tokens_estimate`, `hash`) |
| `llm.response_shape` | Client, nur bei erfolgreichem Aufruf | `call_id`; strukturiert: `keys_present`, `keys_missing`, `keys_extra_count`, `field_sizes` (Anzahl Einträge bzw. Länge je Schemafeld; Namen zusätzlicher Schlüssel stehen nicht drin) oder `json_error`/`json_error_pos`; Text: `chars` |
| `llm.reasoning_shape` | Client, je Antwort mit Denktext (`reasoning_content`, sonst `reasoning`), auch bei `finish_reason: length`; ohne Denktext keine Zeile | `call_id`, `schema_name`, `finish_reason`, `chars`, `tokens` (`reasoning_tokens`), `paragraphs`, `sentences`, `repeated_sentences`, `repeated_share`, `max_sentence_repeats`, `repeated_shingle_share` (wiederholte 8-Wort-Folgen), `quarters` (je Viertel `repeated_share`, `handles`), `schema_keys` (Vorkommen je Schemaschlüssel, nur > 0), `handles` (`e`, `l`, `f`, `total`, `distinct`), `revision_markers` (`total`, `by_word`; feste Wörter wie `wait`, `but`, `warte`, `aber`), `json_drafts` (Entwürfe der Antwort im Denken). Wiederholungen werden nur über Hashes erkannt, die nicht geloggt werden; kein Wort des Denktexts steht in der Zeile |
| `prompt_origin` | Application, je Modellaufruf (`task`: `generate_story`, `story_initialization`, `extract_story_turn_changes` (Zug und Spielstart), `summarize_story`) | `package_id`, `package_version`, `prompt_ids` (Aufgabe, bei der Extraktion zusätzlich Option), `directive_ids` (passt eine ID nicht auf `Ident`, steht `h-<hash>`), `with_evidence` (nur Extraktion), `<abschnitt>_chars` (`system`, `configuration`, `world`, `story`, `narration`, `turns`, `input`, je nach Aufruf) |
| `turn_projection` | Zug-Extraktion | `entity_count` (Einträge im Register), `detailed_count` (davon mit Einzelheiten), `link_count`, `fact_count`, `truncated`, `entities` (je Handle: Entitätstyp, Rolle, Akteur-Kennzeichen), `links` (je Handle: Quell-Handle, Art, Ziel-Handle; `null`, wenn ein Ende nicht im Register liegt) |
| `narration_mentions` | Zug-Extraktion | `narration_chars`, `handles` (Handles, deren Label oder Alias die Erzählung namentlich nennt) |
| `evidence_check` | Zug-Extraktion, je Item | `area`, `index`, `has_evidence`, `in_narration` (Beleg steht wörtlich in der Erzählung; `null` ohne Beleg) |
| `proposal_item` | Freigabe, je Item | `area`, `index`, Felder je Bereich (unten) |
| `proposal_summary` | Freigabe | `total` und die Anzahl je Bereich |

Die Analysezeile `play_story_turn.schedule` (je Zug, nach der Erzählung) trägt `max_parallel_calls` und `summary_alongside_extraction`, so wie sie für diesen Zug gelten. Mit den Dauern aus `llm.call` lässt sich damit vergleichen, welche Einstellung schneller ist.

Die Analysezeile `extract_story_turn_changes.request` (Zug-Extraktion; neben `content` = Verweis auf die Inhaltsdatei, `narration_chars`, `projection_chars`) trägt zusätzlich `base_revision`: die Revision (Zahl) des Spielstands, auf dem der Zug aufbaut. Sie ist textfrei und fehlt in Zeilen älterer Züge sowie überall dort, wo kein Spielzug dahintersteht. Das Vergleichs-Tool [`tools/extraction_bench`](../../tools/extraction-bench.md) liest sie, um die Welt des Zugs aus der Datenbank nachzubauen; bei älteren Zügen schätzt es die Revision über den Zeitpunkt.

Vergleiche: Namen ohne Groß-/Kleinschreibung und ohne Randleerzeichen; Belege
und Namensnennungen in der Erzählung mit vereinheitlichten Leerzeichen und ohne
Groß-/Kleinschreibung.

Felder von `proposal_item` je Bereich:

| Bereich | Felder |
|---|---|
| `new_entities` | `kind`, `role` (immer `null`: die Extraktion schlägt keine Rolle vor), `actor` (immer `false`), `alias_count`, `local_ref_shape`, `same_name_count`, `same_name_as` (Handle der bestehenden Entität mit gleichem Namen, sonst `null`), `same_name_outside_context`, `same_as_state` (Angabe des Modells „gibt es schon“: `none` keine, `valid` Handle eines Eintrags gleicher Art, `unknown` kein Eintrag des Registers, `wrong_kind` andere Art), `same_as` (das Handle, nur bei `valid`, sonst `null`) |
| `entity_updates` | `changed_fields` (`new_name`, `new_conditions`, `ended_conditions`, `aliases`, `profile`), Referenzfelder mit Präfix `handle` |
| `added_links` | `kind`, `quantity`, `description_chars`, Referenzfelder mit Präfix `source` und `target` |
| `removed_links`, `removed_facts`, `deactivated_entities` | `handle_ref_shape`, `handle_resolved` |
| `added_facts` | `statement_chars`, Referenzfelder mit Präfix `subject` (nur mit Subjekt) |
| `knowledge` | Referenzfelder mit Präfix `knower`; bei einem vorhandenen Fakt zusätzlich `handle_ref_shape`, `handle_resolved` |
| `scene` | Referenzfelder mit Präfix `scene` |

Referenzfelder (`<p>` = Präfix): `<p>_ref_shape` (`handle`, `local`, `name_like`, `other`), `<p>_resolved`, `<p>_kind`, `<p>_actor`, `<p>_new` (neu im Vorschlag) und, falls die Referenz nicht aufgelöst wurde, die Namensprüfung gegen die ganze Welt: `<p>_match_count`, `<p>_name_match` (Handle bei genau einem Treffer im Kontext), `<p>_matched_outside_context` (mindestens ein Treffer liegt nicht im Kontext).

## Diagnoseereignisse zu Änderungsvorschlägen

Diese Ereignisse stehen auch im Profil `prod`. Sie enthalten **keine** vom
Modell geschriebenen Referenzwerte, sondern nur den Bereich des Vorschlags und
die Form der Referenz.

| Ereignis | Stufe | Felder |
|---|---|---|
| `proposal_item_dropped` | WARNING | ein Eintrag eines Vorschlags (Zug oder Spielstart, Feld `proposal` = `turn` bzw. `initial_world`) wurde einzeln verworfen, der Rest ging weiter (Architektur `story-turn` Regel 4). Felder siehe „Felder eines verworfenen Eintrags“; kein Modelltext, der Text des Eintrags steht nur in der Inhaltsdatei unter `content_id` |
| `main_quest_failed` | WARNING | ein Aufruf zur Hauptquest ist auch beim zweiten Versuch gescheitert: die Prüfung im Zug (der Zug gilt, die Ziele bleiben) oder die erste Quest beim Spielstart (der Vorschlag entsteht ohne Quest): `call` (`main_quest_check`, `main_quest_next`), `error_kind` |
| `proposal_item_cleaned` | INFO | ein Eintrag wurde geändert, ohne ihn zu verwerfen: `proposal`, `area`, `index`, `cause` (`momentary_condition` = momentaner Zustand, wird nicht gespeichert; `unknown_condition` = beendeter Zustand, den es nicht gibt; `handle_in_text` = ein Handle des Aufrufs (`e3`) oder das Kürzel eines neuen Eintrags (`n1`) stand in einem zu speichernden Text und wurde durch den Namen ersetzt; Handles von Beziehungen und Fakten (`l1`, `f2`) wurden entfernt; `followed_scene` = Aufenthaltsort einer Figur oder Kreatur ohne auflösbaren neuen entfernt, sie folgt dem neuen Schauplatz; `placed_in_scene` = Verbleib eines Gegenstands übersetzt (Gegenstand auf Gegenstand) oder ergänzt (neuer Gegenstand ohne Verbleib); `character_description` = vom Modell vorgeschlagene Beschreibung einer Figur, wird nicht gespeichert; `unusable_profile_text` = Steckbrief-Angabe, die nichts sagt („unbekannt“), als Hintergrund nur die Spielrolle nennt („player“), zu lang ist oder keiner Figur gehört; `profile_already_filled` = Angabe für ein Steckbrief-Feld, in dem schon etwas anderes steht; `unusable_name` = vorgeschlagener Name, der kein Eigenname ist (Fürwort, Umschreibung, „unbekannt“), zu lang ist, einer anderen Figur gehört oder zugleich für zwei Figuren genannt wird), `count` (Anzahl), `content_id`; der entfernte Text bzw. der Name des neuen Orts oder Besitzers steht nur in der Inhaltsdatei (`kind=approve_world_changes.cleaned`) |
| `proposal_approved` | INFO | eine Zeile je freigegebenem Vorschlag, immer: `proposal`, `approved` und `dropped` (Anzahl Einträge) |
| `proposal_partially_approved` | WARNING | eine Zeile je Vorschlag, nur wenn mindestens ein Eintrag verworfen wurde: `proposal`, `approved` und `dropped` (Anzahl Einträge) |
| `proposal_rejected` | WARNING | ein Vorschlag wurde als Ganzes verworfen. Das ist nur noch eine Absicherung, falls die Abschlussprüfung eines Zugs oder der Aufbau der Spielstart-Welt nach der Freigabe doch scheitert: `reason` (Domänentext) und `code`, soweit das verursachende Item bekannt ist `area`, `index`, bei einer Beziehung außerdem `link_kind`, `source_kind`, `target_kind`, `source_new`, `target_new`; `lost_items`. Normalerweise verwirft weder ein Zug noch der Spielstart den ganzen Vorschlag (siehe `proposal_item_dropped`) |

`ref_shape` ist die Form der Referenz, nicht ihr Wert:

| Wert | Bedeutung | Beispiel |
|---|---|---|
| `handle` | Handle der Weltprojektion | `e3`, `l5`, `f13` |
| `local` | Buchstaben gefolgt von Ziffern, kein Handle | `ne1` |
| `name_like` | nur Buchstaben und Leerzeichen | `Maren die Wirtin` |
| `other` | alles andere, auch leer | `e3/x` |

Der Fehlertext, den die Nutzerin oder der Nutzer sieht, bleibt unverändert.

### Felder eines verworfenen Eintrags

Die Freigabe eines Zugs oder des Spielstarts prüft jeden Eintrag des Vorschlags einzeln. Ein Eintrag,
der sich nicht auflösen lässt oder eine Invariante der Domäne verletzt, fällt
mit allem weg, was an ihm hängt; der Rest wird übernommen. Je verworfenem
Eintrag entsteht eine Zeile `proposal_item_dropped`, je Zug (nur bei Verwurf)
eine Zeile `proposal_partially_approved` und je Zug immer eine Zeile
`proposal_approved` mit den Zahlen. Alle Felder sind textfrei (Enums,
Zahlen, Flags, IDs); die Kontext-IDs (`run_id`, `input_id`, …) kommen wie bei
jeder Zeile über den Log-Kontext. Der Text des Eintrags und der Domänentext
stehen nur in der Inhaltsdatei (`kind=approve_world_changes.dropped`),
verknüpft über `content_id`.

| Feld | Bedeutung |
|---|---|
| `area` | Bereich des Eintrags: `new_entities`, `entity_updates`, `added_links`, `removed_links`, `added_facts`, `removed_facts`, `deactivated_entities`, `scene`, `knowledge`; dazu für die Hauptquest `main_quest_progress` und `main_quest_end` |
| `proposal` | `turn` (Zug) oder `initial_world` (Spielstart) |
| `index` | Position des Eintrags im Bereich (ab 0) |
| `code` | Code der verletzten Invariante (`InvariantCode`, Liste unten); bei unbekannter Referenz `entity_unknown`, `link_unknown` oder `fact_unknown`; fehlt bei Folgeverwürfen |
| `cause` | `invariant` (Regel verletzt), `unknown_reference`, `dependency` (hing an einem verworfenen Eintrag, z. B. an einer verworfenen neuen Entität), `pair` (Hälfte eines Ortswechsels, die andere fiel), `conflict` (widerspricht einem anderen Eintrag desselben Vorschlags, beide fallen), `duplicate_name` (neue Entität, die es unter diesem Namen schon gibt: nicht angelegt, Verweise zeigen auf die vorhandene; `area` = `new_entities`, ohne `code`, zählt wie ein verworfener Eintrag), `same_as` (der Name passt nicht, aber das Modell nennt selbst das Handle der vorhandenen: sonst wie `duplicate_name`), `body_part` (neuer Gegenstand, der nur ein Körperteil oder eine Geste einer Figur ist), `not_a_thing` (neuer Gegenstand, den das Modell selbst als Teil, Wirkung, Geste oder Kulisse einordnet; die Einordnung steht als `item_type` in der Inhaltsdatei), `still_in_use` (Stilllegung eines Gegenstands, über den derselbe Vorschlag etwas Speicherbares ändert oder verknüpft; er bleibt aktiv), `location_without_successor` (Ort, Besitzer oder Behälter ohne neuen entfernt, bei einer Figur oder Kreatur zudem ohne Schauplatzwechsel; der alte bleibt), `superseded` (Verbleib eines Gegenstands, den ein anderer desselben Vorschlags überstimmt), `only_mentioned` (neuer Gegenstand ohne Verbleib, der nur in wörtlicher Rede vorkommt), `returned` (neuer Gegenstand, der als liegengelassener gleichen Namens wieder aktiv wird; `area` = `new_entities`, ohne `code`, zählt wie ein verworfener Eintrag), `duplicate` (Fakt oder Beziehung, die nach den Entfernungen schon gilt oder im Vorschlag schon davor steht) |
| `dependency_area`, `dependency_index` | der Eintrag, an dem dieser hing bzw. mit dem er sich widersprach; bei `duplicate_name` die frühere neue Entität desselben Vorschlags, auf die umgeleitet wurde |
| `ref_shape` | Form einer nicht auflösbaren Referenz (Wert nie) |
| `entity_kind` | `EntityKind` einer neuen Entität |
| `link_kind` | Art der Beziehung (`RelationKind`-Wert), nur bei `added_links` |
| `source_kind`, `target_kind` | `EntityKind` von Quelle und Ziel, nur bei `added_links` |
| `source_new`, `target_new` | `true`, wenn die Entität im selben Vorschlag neu angelegt wird |
| `content_id` | Verweis auf den Eintrag (Text, Grund) in `story-game.content.jsonl` |

Auch Fehler, die schon beim Zusammenbau eines Eintrags auftreten (z. B.
Beziehung auf sich selbst, unerlaubte Menge), verwerfen nur diesen Eintrag.
Scheitert die Szene, bleibt die bisherige Szene. Sind alle Einträge ungültig,
ist der Zug trotzdem erzählt und gespeichert, mit leerer Änderungsmenge. Der
Log-Viewer (`tools/content_log_web.py`) zeigt sie im Reiter „Verworfen“ mit Regelcode,
Bereich/Position, Ursache und Text, filterbar nach Regel, Bereich und Ursache
(`docs/tools/content-log-web.md`).

Codes (`story_game.domain.InvariantCode`): `unclassified`, `duplicate_id`,
`entity_alias_duplicate`, `entity_actor_kind`, `entity_kind_change`,
`entity_label_change`,
`entity_profile_kind`, `entity_profile_change`, `profile_field_too_long`,
`entity_unknown`, `link_unknown_entity`, `link_self_reference`,
`link_quantity_not_positive`, `link_quantity_kind`,
`located_in_target_not_location`, `located_in_duplicate`,
`possesses_source_not_actor`, `possesses_target_not_item`,
`possesses_duplicate_owner`, `contains_location_in_item`,
`member_of_target_not_faction`, `knows_requires_actors`,
`fact_unknown_subject`, `fact_unknown`, `knowledge_actor_invalid`,
`knowledge_unknown_fact`, `knowledge_duplicate`, `knowledge_time_order`,
`goal_unknown_entity`, `goal_reference_duplicate`, `goal_unknown`,
`goal_owner_not_player`, `goal_period_invalid`, `goal_main_already_open`,
`goal_end_without_quote` (Ende der Hauptquest ohne Belegstelle, die Quest
bleibt offen),
`link_unknown`, `scene_duplicate`, `scene_unknown_entity`, `scene_not_location`,
`momentary_fact` (kein Fehler des Modells: es hat den Fakt als momentan
eingeordnet, deshalb wird er nicht gespeichert; automatisch abgelaufene
Szenen-Fakten erscheinen nicht als verworfen).
Codes werden gezählt und ausgewertet; sie werden nicht umbenannt.

## httpx

Der Logger `httpx` schreibt nur ab WARNING. Die Zeilen `HTTP Request: …`
erscheinen nicht mehr; `llm.call` fasst jeden Aufruf zusammen.

## Ausgabe und Rotation

Standardmäßig wird nach `logs/story-game.log` geschrieben. Die Datei rotiert
bei 10 MiB und behält fünf Backups. Im Modus `debug` kommen
`logs/story-game.debug.jsonl` (10 MiB × 5) und `logs/story-game.content.jsonl`
(50 MiB × 5) hinzu. Pfade, Größen und Backup-Zahlen aller drei Dateien stehen
in `[logging]` (`file_*`, `analysis_file_*`, `content_file_*`). Im
Docker-Compose-Betrieb wird `Backend/logs` in den Backend-Container gemountet,
damit die Dateien Container-Neustarts übersteht.

Das Logging ergänzt typisierte Fehler und ersetzt sie nicht. Wiederkehrende
Modellfehler, verworfene Änderungsvorschläge, Revisionskonflikte und
Zusammenfassungsfehler werden als Diagnoseereignisse sichtbar. Das Frontend
meldet nicht-401-Tooling-Fehler über
`POST /api/v1/diagnostics/frontend-errors`; der Endpoint benötigt eine
Sitzung und erzeugt `FrontendToolingError`. 401-Fehler werden nicht gemeldet;
das Frontend zeigt dann die Startseite mit „Anmelden“.

Eine gescheiterte Anmeldung steht als `login_failed` (WARNING) im Log, mit
`reason` (`login_rejected`, `provider_unavailable`, `store_unavailable`) und
`message`. Cookies, Codes und Tokens stehen nicht im Log: Das Backend
protokolliert die Rückkehradresse der Anmeldung ohne Parameter, nginx lässt sie
und die Abmeldeadresse von Keycloak im Zugriffslog ganz weg.
