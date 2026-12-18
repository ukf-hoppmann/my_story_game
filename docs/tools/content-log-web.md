# Inhaltslog-Ansicht (Web)

Kleines, **unabhängiges Hilfswerkzeug** zum Lesen von `story-game.content.jsonl`.
Es ist kein Teil des Spiels: Das Backend importiert es nicht, es hat keine
Abhängigkeiten außer der Python-Standardbibliothek und liest nur.

Dateien: `tools/content_log_web.py` (Server) und `tools/content_log_web.html`
(Seite). Zerlegung und Formatierung der Einträge kommen aus
`tools/content_log_view.py`.

## Start

Im Repository-Root:

```bash
python -m tools.content_log_web
python -m tools.content_log_web Backend/logs/story-game.content.jsonl --port 8765 --open
```

Alternativ aus dem Story-Starter: `./story-starter content-log` (öffnet den Browser; `--no-open`, `--port`, `--log` möglich).

Dann `http://127.0.0.1:8765/` öffnen. Rotierte Dateien (`.1`, `.2`, …) werden
mitgelesen. Fehlt die Datei, endet das Tool mit Exitcode 2. Beenden mit Strg+C.

## Bedienung

- **Links:** alle Einträge, gruppiert nach Eingabe (`input_id`), mit Uhrzeit und
  Abstand zum vorherigen Eintrag (über 30 s rot, so sieht man langsame
  Modellaufrufe).
- **Filter:** Volltextsuche (Enter), Art, Lauf, Eingabe. Ein Klick auf eine ID im
  Detail filtert auf genau diese ID.
- **Rechts:** jeder Abschnitt einzeln aufklappbar mit Größe und „Kopieren“:
  System-Prompt, User-Prompt, Modellparameter, JSON-Schema (zugeklappt), Antwort,
  Reasoning, Usage. Zusätzlich die Rohdaten des Eintrags.
- **Tasten:** `j`/`k` oder Pfeile wechseln den Eintrag, `/` fokussiert die Suche.
- **Automatisch:** lädt alle 3 s neu, solange das Spiel läuft.

## Sicherheit

Die Seite zeigt Prompts und Story-Texte, nur für den Eigentümer. Der Server
bindet nur an `127.0.0.1` und weist fremde `Host`-Header ab.

## Tests

```bash
python -m pytest tools/tests/test_content_log_web.py -q
```
