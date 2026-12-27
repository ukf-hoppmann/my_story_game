# Inhaltslog-Ansicht (Web)

Kleines, **unabhängiges Hilfswerkzeug** zum Lesen von `story-game.content.jsonl`.
Es ist kein Teil des Spiels: Das Backend importiert es nicht, es hat keine
Abhängigkeiten außer der Python-Standardbibliothek und liest nur.

Dateien: `tools/content_log_web.py` (Server) und `tools/content_log_web.html`
(Seite). Zerlegung und Formatierung der Einträge kommen aus
`tools/content_log_view.py`, die Titel der Prompt-Bausteine aus
`tools/content_log_prompts.py`.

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
| `story-game.content.jsonl` | Argument `log` | die Einträge der Liste, Prompts, Antworten, Reasoning (rotierte Dateien inklusive); `game_run.name` (`run_id`, `name`) liefert den Spielnamen und erscheint nicht als Zeile |
| `story-game.log` | `--log-file`, sonst neben der Inhaltsdatei | je Modellaufruf (`call_id`) Ergebnis, `error_kind`, `finish_reason`, HTTP-Status, Token, Dauer aus `llm.call`; Hinweise am Versuch aus `model_call_failed`, `proposal_rejected` (Code, Bereich), `proposal_item_dropped` |
| `story-game.debug.jsonl` | `--analysis-file`, sonst neben der Inhaltsdatei | `llm.reasoning_shape` (Wiederholungsanteil je Viertel, häufigste Schemaschlüssel), `play_story_turn.start` (mit `turn_number`)/`.done` als Versuchsgrenze bzw. Abschluss; `propose_game_run.done`/`confirm_game_run_proposal.*` verbinden einen Spielstart mit seinem Lauf |

Die beiden letzten Dateien sind optional (rotierte Dateien werden mitgelesen).
Fehlen sie, fehlt nur die jeweilige Information; die Kopfzeile nennt dann
„ohne story-game.log“ bzw. „ohne Analysedatei“. Es wird nichts
zusammengeführt gespeichert, nur angezeigt. Alle drei Dateien werden bei
Änderung neu gelesen.

## Bedienung

Kopfzeile (dunkel): Titel, Zahl der Einträge und Versuche (dazu „ohne
story-game.log“ bzw. „ohne Analysedatei“, wenn eine Datei fehlt), Suchfeld,
Neu-laden-Knopf und „live“ (lädt alle 3 s neu, solange das Spiel läuft;
abschaltbar; die Seite wird nur bei geänderten Daten neu gezeichnet, und die
Leseposition in langen Texten bleibt dabei erhalten). Darunter fünf Reiter. Fast jede Überschrift, jeder Code, jedes
Abzeichen und jede Kennzahl hat einen **Hovertext** (Erklärungen stehen
gesammelt in `tools/content_log_glossary.py`).

Wo das Log den Spielnamen kennt (Eintrag `game_run.name` der Inhaltsdatei,
siehe unten), heißt ein Versuch in allen Reitern „<Spielname> · Zug <n> ·
Versuch <k> von <m>“; Anfragen ohne Eingabe heißen „<Spielname> · Spielstart“
bzw. „<Spielname> · Szenenbild“ (die Art folgt aus den Einträgen). Alte Logs
ohne diese Einträge zeigen weiter die bisherigen ID-Bezeichnungen.

![Züge](content-log-web.png)

- **Züge:** vier Kennzahlen (Ø Zugdauer, davon Extraktion in %, Übernommen,
  Verworfen) und eine Zeile je Versuch: Zug (Kurz-ID · Versuch, „Versuch 2 von
  3“), Stand (fertig, Fehlschlag, Limit erreicht, läuft, unterbrochen), Gesamt-,
  Story- und Extraktionsdauer (gelb ab 60 s), Denk-Tokens, Übernommen,
  Verworfen. Ein Klick auf die Verworfen-Zahl springt in den Reiter
  „Verworfen“, gefiltert auf diesen Zug.
- **Zug-Detail:** Ein Klick auf eine Zeile in „Züge“ (oder auf die Zugangabe in
  „Verworfen“ und „Modellaufrufe“, bzw. „Detail“ in „Chronologisch“) öffnet
  die Detailseite des Versuchs: Kopf (Name, Zug, Versuch, Stand, Gesamt-/Story-/
  Extraktionsdauer, Denk-Tokens, übernommen/verworfen), **Ablauf** (Schritte in
  Reihenfolge mit Dauer und Ergebnis-Abzeichen), das Textraster mit dem Leser wie
  in „Texte“ und die verworfenen Einträge des Versuchs mit den Regel-Hovertexten.
  „← vorheriger Versuch“ / „nächster Versuch →“ blättern in der Liste, „← zurück
  zur Liste“ schließt die Seite. Die Adresse trägt `#zug=<Zug>`; Neuladen und
  Lesezeichen behalten den offenen Versuch.

![Zug-Detail](content-log-web-zug.png)

- **Verworfen:** Chips für Regel (Code, mit Anzahl), Bereich (Beziehungen, Neue
  Dinge, Fakten, Szene, Entfernte Beziehungen, …) und Ursache (Regelverstoß,
  Abhängigkeit, Widerspruch, Paar (Ortswechsel, Gegenstand), Unbekannter Verweis, Gleicher Name (umgeleitet)); ein Klick
  filtert, ein zweiter hebt auf. „ohne Regelcode“ sind Folgeverwürfe. Die
  Tabelle zeigt Zug, Bereich und Position, Regelcode, Ursache und den
  Eintragstext; ein Klick öffnet rechts Regelerklärung, Ursache, „hing an“,
  Arten, Zug, den Text des Eintrags (aus der Inhaltsdatei über `content_id`)
  und die Sprünge „Zum Zug springen“ und „Extraktions-Antwort öffnen“.
- **Modellaufrufe:** alle Aufrufe nach Dauer absteigend: Schritt und Zug,
  Modell, Dauer mit Balken (grün, gelb ab 60 s, rot bei Fehler), Tokens (Prompt
  → Antwort), Anteil Denken, Ergebnis. Ein Klick öffnet die Texte des Aufrufs.
- **Texte:** Zug wählen; das Raster zeigt je Modellaufruf eine Zeile und immer
  in dieser Reihenfolge die Spalten 1 System-Prompt, 2 User-Prompt, 3 Denken,
  4 Antwort, 5 Ergebnis (was das Programm daraus gemacht hat, z. B. „14
  übernommen, 2 verworfen“). Jede Zelle nennt die Größe in Zeichen und öffnet
  den Text, fehlende Teile sind gestrichelt. Darunter der Leser mit
  Brotkrumen („Zug › Schritt › Teil“), der Abschnittsliste links, „zurück“ und
  „weiter“ entlang der Rasterreihenfolge, „Kopieren“ und der `content_id`.

![Texte](content-log-web-texte.png)

![Verworfen](content-log-web-verworfen.png)

- **Bausteine der Prompts:** System- und User-Prompt zeigen über jedem Teil
  eine Titelzeile (in „Texte“, Zug-Detail und „Chronologisch“). Beim
  System-Prompt nennt sie Aufgabe, Direktive oder Option; erkannt wird nur
  wortgleicher Text aus den Dateien unter `Backend/prompts`, alles andere (etwa
  im Admin geänderte Prompts) heißt „nicht zugeordnet“. Beim User-Prompt kommen
  die Titel aus seinen Abschnittsmarken (`[world_state]` usw.). „Kopieren“
  liefert den Text ohne Titel.
- **Chronologisch:** die bisherige Ansicht (Eingaben, Versuche, ein
  Modellaufruf = eine Zeile mit Schritt-Abzeichen) in Karten, mit den Filtern
  Art, Lauf, Eingabe und „nur Fehlschläge“; rechts Anfrage und Antwort mit
  allen Abschnitten. Ein Versuch beginnt mit jedem
  `select_story_turn_context.request` (fehlt er: `play_story_turn.start`);
  Einträge ohne `input_id` bilden Gruppen je `request_id`.
- **Tasten:** `j`/`k` oder Pfeile wechseln die Zeile (im Reiter
  „Chronologisch“ und in den Tabellen), `/` fokussiert die Suche. Die Suche
  (Enter) durchsucht in „Chronologisch“ alle Einträge, in den anderen Reitern
  filtert sie die Tabellenzeilen.

Die Screenshots entstanden mit **erfundenen** Logdateien, nicht mit echten.

### Was die Logs hergeben (und was nicht)

- **Übernommen** kommt aus `proposal_approved` (eine Zeile je Zug, ab
  Backend 0.5.10). Ältere Logs haben die Zahl nur bei Versuchen mit
  verworfenen Einträgen (`proposal_partially_approved`); dort zeigt die
  Tabelle ohne Verwurf „alle“.
- **Limit erreicht** heißt: ein Aufruf endete mit `finish_reason=length`
  (Token-Limit, Antwort abgeschnitten); eine echte Zeitüberschreitung des Transports wird als
  „Fehlschlag“ gezeigt.
- **Spielname und Zugnummer** stehen nur in der Inhaltsdatei (`game_run.name`)
  bzw. als Zahl (`turn_number`) in der Analysedatei; Betriebslog und Analyse
  enthalten nie einen Namen. Ein Spielstart kennt seinen Lauf erst beim
  Bestätigen; die Zuordnung läuft über `proposal_id` der Analysedatei. Ein nie
  bestätigter Spielstart behält die ID-Bezeichnung.
- **Anfragen ohne Zug** (Spielstart, Szenenbild) haben keine Fertig-Marke: ihr
  Stand folgt den Aufrufen (alle beantwortet: „fertig“; ein Fehler: „Fehlschlag“;
  einer wartet noch: „läuft“).
- **Dauerformat:** überall gleich; unter 60 s „N s“ (unter 10 s mit einer
  Nachkommastelle und Komma, „5,0 s“), ab 60 s „M min SS s“
  (`tools/content_log_format.py`, von der Seite gespiegelt, ein Test
  vergleicht beide).
- **Zugdauer** ist die Spanne vom ersten bis zum letzten Eintrag des Versuchs,
  nicht die gemessene Laufzeit des Zugs.
- **Denk-Tokens**, Modell und Token je Aufruf kommen aus `llm.call` bzw. der
  Antwort; fehlen sie dort, bleibt „–“.
- **Ergebnis** im Textraster: Extraktion aus `proposal_approved` bzw. `proposal_partially_approved`
  (sonst Hinweis auf die Freigabe), andere Schritte aus dem folgenden
  `<Schritt>.result`-Eintrag; fehlt er, ist die Zelle leer.

## Schnittstellen der Seite

Nur lesende JSON-Endpunkte (`GET`), alle mit Host-Prüfung: `/api/turns`
(Zeilen und Kennzahlen), `/api/dropped?code=&area=&cause=&turn=` (Filter
`code=_none` für Folgeverwürfe), `/api/calls`, `/api/texts?turn=<input_id>&attempt=<n>`,
`/api/glossary`, `/api/turn?turn=<input_id>:<n>` (Detailseite; 404 für einen unbekannten Versuch), dazu `/api/overview`, `/api/entries`, `/api/entry/<n>`.

Die Auswertung liegt in `tools/content_log_insights.py` (Züge, verworfene
Einträge, Aufrufe, Textraster) und `tools/content_log_overview.py`
(Gruppierung); die Erklärtexte in `tools/content_log_glossary.py`. Alles sind
reine Funktionen ohne Backend-Import.

## Sicherheit

Die Seite zeigt Prompts und Story-Texte, nur für den Eigentümer. Der Server
bindet nur an `127.0.0.1` und weist fremde `Host`-Header ab.

## Tests

```bash
PYTHONPATH=Backend/src python -m pytest tools/tests -q
```

Der Test `test_content_log_glossary.py` importiert `story_game.domain` (nur im
Test) und prüft, dass jeder `InvariantCode` einen Erklärtext hat. Neuer Code in
der Domäne braucht also einen Eintrag in `RULE_HELP`.
