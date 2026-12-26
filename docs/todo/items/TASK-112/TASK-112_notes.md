# TASK-112 — Provider-Adapter zu einem Satz für alle Anbieter zusammenlegen

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. In `main` seit Backend 0.9.3. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Vorgehen passt, wenn jeder Anbieter und jedes Modell weiter eine eigene Ausgabe haben kann (Owner, 2026-12-26)
  - Bildprompt-Adapter nutzen denselben Ablauf und protokollieren ungültige Antworten (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-112_spec.md; `docs/development/architecture/llm-integration.md` §4; `infrastructure/llm/openai_compatible/scene_image_adapters.py` (Vorbild)

State confirmed after entry 2026-12-26 — Abschluss (788918c1f3b0)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- LM Studio, Groq und Gemini haben je fünf Adapter unter `Backend/src/story_game/infrastructure/llm/<anbieter>/`. Nach Ersetzen des Anbieternamens sind alle 15 Dateien paarweise gleich (0 Zeilen Unterschied).
- Zwei der drei Sätze sind überflüssig: 614 Zeilen Code. Die Adaptertests von Groq und Gemini (1148 Zeilen) sind bis auf zwei zusätzliche LM-Studio-Tests in `test_adapter.py` ebenfalls Kopien.
- `api/app.py` nennt für jede Aufgabe alle drei Klassen einzeln. Ein vierter Anbieter bräuchte fünf neue Klassen und Einträge an fünf Stellen.
- **Vorschlag:** wie `scene_image_adapters.py` eine Klasse je Aufgabe mit `provider_id` und `provider_label`. `settings.py` je Anbieter und die `Routing*Adapter` bleiben.
- **Zu beachten:** Das Vorbild protokolliert ungültige Antworten nicht, die 15 Adapter schon (`log_invalid_response`). Der gemeinsame Ablauf muss das übernehmen; die Bild-Adapter können es dabei mitbekommen.
- **Regel:** `llm-integration` §4 verlangt, dass ein Adapter zu einer Anbieter-Modell-Kombination übersetzt. Jede gebaute Instanz ist an genau einen Anbieter gebunden, wie heute bei den Bild-Adaptern.
- Betroffen sind auch die Tests `test_live.py`, `human_test_support.py`, `test_story_initialization_live.py` und drei Log-Tests unter `Backend/tests/api/`, die die alten Klassen importieren.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen und Besonderheiten je Anbieter und Modell

### Discussed

- Vorgelegter Plan: ein gemeinsamer Ablauf, fünf kleine Klassen je Aufgabe, eine Anbieterliste in `app.py`, Tests zuerst und nur einmal.
- Bedingung des Owners: Jeder Anschluss und jedes Modell soll eine eigene Ausgabe haben können. Der Adapter soll wiederverwendbar bleiben und trotzdem auf Besonderheiten reagieren.
- Stand heute: Je Anbieter geht das über die eigene Klasse, genutzt wird es nirgends; die Dateien sind gleich. Für ein einzelnes Modell gibt es keine vorgesehene Stelle, es bräuchte eine Abfrage mitten in einer Anbieterklasse.
- Folge für den Plan: Was abweichen kann, wird übergeben statt kopiert. Das Format (Anfrage bauen, Antwort lesen) ist ein eigener Baustein mit gemeinsamem Standard, austauschbar je Anbieter und je Modell.

| Weg | Für | Gegen |
|---|---|---|
| Format als übergebener Baustein (gewählt) | nur die Abweichung wird geschrieben, auch je Modell | eine Stelle mehr im Aufbau |
| Klassen je Anbieter behalten | nichts zu tun | dreifacher Code, je Modell trotzdem keine Stelle |

- Heute gibt es keine Besonderheit; es wird deshalb auch keine eingebaut, nur die Stelle dafür, geprüft mit einem Testbeispiel. `llm-integration` §4 erlaubt eine Sonderbehandlung je Modell erst, wenn das Modell nachweislich abweicht.

### Decided

- Vorgehen bestätigt unter dieser Bedingung; sie steht als Kriterium 6 im Task (Owner, 2026-12-26).
- Bildprompt-Adapter kommen mit auf den gemeinsamen Ablauf und protokollieren ungültige Antworten ohne den Text (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Umsetzung

### Discussed

- Gebaut: `task_adapter.py` (Ablauf, `WireFormat`), je Aufgabe eine Klasse, `providers.py` (`ChatProvider`, `TaskFormats`, `adapters_by_provider`); `app.py` baut alle 21 Instanzen aus einer Liste. Die 15 Adapterdateien sind gelöscht.
- Vergleich alt gegen neu: 570 Szenarien über alle 15 Kombinationen (Ergebnis, Log-Einträge, Anfrage, mit Fake-Client und echtem Client) sind identisch.
- Unterschied im Bestand, beibehalten: Die Textadapter melden bei falschem Provider „Der LM-Studio-Adapter“, die Bildprompt-Adapter „Der LM Studio-Adapter“. Groq und Gemini sind davon nicht betroffen; zwischen den Anbietern gibt es sonst keinen Unterschied.
- Ergänzt gegenüber der Spec: nichts an Verhalten. Kein echtes Modell hat ein eigenes Format.
- Tests: Backend 2522 bestanden, 10 übersprungen (Live); Tools 187; mypy weiter 87 Meldungen, keine in neuen Dateien. Code netto 648 Zeilen weniger, Tests netto 738.

Zuordnung alt → neu (Ordner `tests/infrastructure/llm/`, neu in `openai_compatible/`):

| Alt (`lmstudio`, `groq`, `gemini`) | Neu, je Anbieter parametrisiert |
|---|---|
| `test_adapter.py` | `test_story_generation_adapter.py` |
| `lmstudio`: Log ohne Modelltext (samt `validation_errors`) | `test_task_adapter_behaviour.py` und `test_story_generation_adapter.py` |
| `lmstudio`: gemeinsame `call_id` | `test_task_adapter_behaviour.py` |
| `test_initialization_adapter.py` | `test_story_initialization_adapter.py` |
| `test_initial_extraction_adapter.py` | `test_initial_extraction_adapter.py` |
| `test_turn_extraction_adapter.py` | `test_turn_extraction_adapter.py` |
| – | `test_summary_adapter.py`, `test_adapter_formats.py`, Log-Test in `test_scene_image_adapters.py` |

### Decided

- Nichts Neues.

### Open

- Nichts.

## 2026-12-26 — Abschluss

### Discussed

- Der Owner hat den Abschluss zusammen mit der Story bestätigt.

### Decided

- `TASK-112` ist abgeschlossen (Owner).

### Open

- Nichts.
