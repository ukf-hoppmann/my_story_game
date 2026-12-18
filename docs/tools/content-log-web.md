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
python -m tools.content_log_web --log-file pfad/story-game.log --analysis-file pfad/story-game.debug.jsonl
```

Alternativ aus dem Story-Starter: `./story-starter content-log` (öffnet den Browser; `--no-open`, `--port`, `--log`, `--log-file`, `--analysis-file` möglich).

Dann `http://127.0.0.1:8765/` öffnen. Rotierte Dateien (`.1`, `.2`, …) werden
mitgelesen. Fehlt die Datei, endet das Tool mit Exitcode 2. Beenden mit Strg+C.

## Quellen

| Datei | Standard | Liefert |
|---|---|---|
| `story-game.content.jsonl` | Argument `log` | die Einträge der Liste, Prompts, Antworten, Reasoning (rotierte Dateien inklusive) |
| `story-game.log` | `--log-file`, sonst neben der Inhaltsdatei | je Modellaufruf (`call_id`) Ergebnis, `error_kind`, `finish_reason`, HTTP-Status, Token, Dauer aus `llm.call`; Hinweise am Versuch aus `model_call_failed`, `proposal_rejected` (Code, Bereich), `proposal_item_dropped` |
| `story-game.debug.jsonl` | `--analysis-file`, sonst neben der Inhaltsdatei | `llm.reasoning_shape` (Wiederholungsanteil je Viertel, häufigste Schemaschlüssel), `play_story_turn.start`/`.done` als Versuchsgrenze bzw. Abschluss |

Die beiden letzten Dateien sind optional (rotierte Dateien werden mitgelesen).
Fehlen sie, fehlt nur die jeweilige Information; die Kopfzeile nennt dann
„ohne story-game.log“ bzw. „ohne Analysedatei“. Es wird nichts
zusammengeführt gespeichert, nur angezeigt. Alle drei Dateien werden bei
Änderung neu gelesen.

## Bedienung

- **Links:** je Eingabe (`input_id`) ein Kopf, darunter die **Versuche**. Ein
  neuer Versuch beginnt mit jedem `select_story_turn_context.request` (fehlt er,
  mit `play_story_turn.start` aus der Analysedatei), so sind Wiederholungen
  derselben Eingabe erkennbar („Versuch 2 von 5“, dazu „nach 6 min 12 s
  Pause“). Der Kopf nennt den Stand: ✅ fertig, ❌ Fehlschlag (z. B.
  „Extraktion abgebrochen (Limit)“, „Spielstart: Story: HTTP 400“), ⏳ läuft,
  ⚪ unterbrochen, dazu die Dauer und gelbe Hinweise (verworfener Vorschlag,
  verworfene Einträge, fehlgeschlagener Modellaufruf). Versuche sind
  einklappbar, der neueste je Eingabe ist offen. Einträge ohne `input_id`
  (Spielstart, Szenenbild) bilden eigene Gruppen je `request_id`.
- **Ein Modellaufruf = eine Zeile:** `openai_compatible.request` und
  `raw_response` mit gleicher `call_id` sind zusammengefasst: Schritt, Token
  (Prompt → Antwort, davon Denken), Dauer und Badge (ok, Limit erreicht,
  HTTP 400, Fehlerart, läuft, keine Antwort). Dauer grün, über 60 s gelb,
  bei Fehlern rot. Zeiten stehen nur bei Aufrufen und Pausen, keine „+0.0 s“.
- **Namen:** z. B. „Kontext wählen“, „Story erzeugen“, „Extraktion“, „Freigabe“,
  „Zusammenfassung“, „Spielstart: Story“, „Spielstart: Welt“, „Szenenbild“;
  der technische Name steht klein daneben. Unbekannte Arten behalten den
  technischen Namen.
- **Filter:** Volltextsuche (Enter), Art, Lauf, Eingabe und **nur Fehlschläge**
  (nur fehlgeschlagene Versuche mit ihren fehlerhaften Aufrufen). Ein Klick auf
  eine ID im Detail filtert auf genau diese ID.
- **Rechts:** ein Klick auf einen Aufruf zeigt die Log-Infos und Anfrage UND
  Antwort mit allen Abschnitten (System-/User-Prompt, Modellparameter,
  JSON-Schema zugeklappt, Antwort, Reasoning, Usage, Rohdaten), jeweils mit
  Größe und „Kopieren“.
- **Tasten:** `j`/`k` oder Pfeile wechseln den Eintrag, `/` fokussiert die Suche.
- **Automatisch:** lädt alle 3 s neu, solange das Spiel läuft.

![Ansicht](content-log-web.png)

Die Gruppierung liegt in `tools/content_log_overview.py` (reine Funktionen,
ebenfalls ohne Backend-Import).

## Sicherheit

Die Seite zeigt Prompts und Story-Texte, nur für den Eigentümer. Der Server
bindet nur an `127.0.0.1` und weist fremde `Host`-Header ab.

## Tests

```bash
python -m pytest tools/tests -q
```
