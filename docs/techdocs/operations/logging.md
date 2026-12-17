# Logging und Diagnose

Die Anwendung schreibt Logs nach stdout und — sofern konfiguriert — in eine
rotierende Datei. Die zentrale Konfiguration liegt in
[`Backend/configs/app.toml`](../../../Backend/configs/app.toml) unter `[logging]`.

## Profile

`prod` ist das sichere Profil für normale Ausführung. Es schreibt typisierte,
vorab begrenzte Diagnoseereignisse, aber keine ungefilterten Prompts,
Spielerprosa oder Provider-Rohantworten.

`debug` ist ausdrücklich für lokale Untersuchung gedacht. Zusätzlich zu den
Diagnoseereignissen werden detaillierte Transformationsschritte sowie in den
OpenAI-kompatiblen Provider-Clients (LM Studio, Groq und Gemini) rohe Prompts
und Providerantworten ausgegeben. Dieses Profil darf nicht gegen eine reale
spielerbezogene Umgebung verwendet werden.

Die aktuelle Repository-Konfiguration steht bewusst auf `mode = "debug"`.
Für einen sicheren normalen Lauf muss sie auf `prod` gesetzt oder per
Umgebungsvariable überschrieben werden:

```bash
export STORY_GAME_LOG_MODE=prod
export STORY_GAME_LOG_LEVEL=INFO
```

Umgebungsvariablen überschreiben die TOML-Datei; diese überschreibt den
Hardcoded-Default.

## LLM-Ereignisse im Profil `prod`

Jeder Modellaufruf über einen OpenAI-kompatiblen Provider-Client (LM Studio,
Groq, Gemini) erzeugt eine Logzeile. Sie enthält nur Größen, Zähler und den
Fehlertext des Providers, **nie** Prompts, Story- oder Modelltext, auch keinen
Auszug. Läuft der Aufruf in einem Hintergrund-Zug, tragen alle Zeilen
zusätzlich `run_id` und `input_id`.

| Ereignis | Stufe | Wann | Wichtige Felder |
|---|---|---|---|
| `llm.call` | INFO bei Erfolg, WARNING bei Fehler | nach jedem Aufruf | `call_type` (Schemaname, z. B. `story_generation`, sonst `unstructured`), `model`, `duration_ms`, `http_status`, `finish_reason`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `reasoning_tokens`, `content_chars`, `reasoning_chars`, `result` (`ok`/`error`), `error_kind`; bei HTTP ≥ 400 zusätzlich `provider_error` (Fehlertext des Providers, auf 500 Zeichen gekürzt) |
| `llm.response_invalid` | WARNING | der Aufruf lieferte Text, den der Adapter verwarf | `call_type`, `model`, `error_class`, `chars`, `first_char`/`last_char` (Zeichenklasse, z. B. `open_brace`, `angle`, `backtick`, `letter`), `think_open_tags`, `think_close_tags`, `code_fences`, `json_error` + `json_error_pos` + `json_length` (nur Fehlerart und Position), `keys_present`/`keys_missing`/`keys_extra` (Schlüsselnamen der obersten Ebene, Extras gekürzt), `field_sizes` (Länge bzw. Anzahl Einträge je Schemafeld), `validation_errors` (nur Feldpfad und Fehlertyp, keine Werte) |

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
```

Zeilen eines einzelnen Zugs findet man über `run_id`/`input_id` (z. B. mit
`grep <input_id> Backend/logs/story-game.log`).

## Ausgabe und Rotation

Standardmäßig wird nach `logs/story-game.log` geschrieben. Die Datei rotiert
bei 10 MiB und behält fünf Backups. Der Pfad, die Größe und die Anzahl der
Backups können in `[logging]` angepasst werden. Im Docker-Compose-Betrieb wird
`Backend/logs` in den Backend-Container gemountet, damit die Datei Container-
Neustarts übersteht.

Das Logging ergänzt typisierte Fehler und ersetzt sie nicht. Wiederkehrende
Modellfehler, verworfene Änderungsvorschläge, Revisionskonflikte und
Zusammenfassungsfehler werden als Diagnoseereignisse sichtbar. Das Frontend
meldet nicht-401-Tooling-Fehler über
`POST /api/v1/diagnostics/frontend-errors`; der Endpoint benötigt den
bestehenden Keycloak-Bearer-Token und erzeugt `FrontendToolingError`. 401-
Fehler werden nicht gemeldet, sondern führen im Frontend zu einem Re-Login.
