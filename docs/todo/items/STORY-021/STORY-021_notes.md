# STORY-021 — Log-Viewer übersichtlich machen: gezielt finden statt durchlesen

## State

- Goal/Status: Umgesetzt auf Branch `claude/story-021-log-viewer`; Mock-up vom Owner freigegeben; wartet auf Abnahme mit echten Logs. (2026-12-21)
- Next step: Owner öffnet `./story-starter content-log` mit echten Daten und bestätigt die Gestaltung oder nennt Änderungen. (2026-12-21)
- Open:
  - Abnahme der Gestaltung und der Zahlen mit echten Logs (2026-12-21)
  - „Übernommen“ ist nur bei Zügen mit Verwurf als Zahl geloggt (2026-12-21)
- Decided:
  - Der Log-Viewer ist die Stelle für Entwickler-Infos, nicht das Spiel. (2026-12-21)
  - Gewünscht: Hovertexte, gezielte Ansichten neben der chronologischen, deutlich schönere Optik, schnelles Finden. (2026-12-21)
  - Fünf Reiter: Züge, Verworfen, Modellaufrufe, Texte, Chronologisch (Mock-up freigegeben). (2026-12-21)
  - Das Tool bleibt eigenständig (nur Standardbibliothek, read-only, 127.0.0.1); die Regel-Erklärungen stehen einmal in `tools/content_log_glossary.py`, ein Test sichert die Abdeckung aller `InvariantCode`. (2026-12-21)
- References: `TASK-082` (Viewer), `TASK-091` (verworfene Einträge), `docs/tools/content-log-web.md` (2026-12-21)

State confirmed after entry 2026-12-21 — Umsetzung (Mock-up freigegeben) (8e5442943f06)

## 2026-12-21 — Anlage aus TASK-091

### Discussed

- Bei `TASK-091` ging es darum, wie der Owner beim Entwickeln sieht, welche Einträge verworfen wurden. Vorschlag: im Log-Viewer statt im Spiel.

### Decided

- Owner: Der Log-Viewer ist die richtige Stelle. Er soll verbessert werden: Hovertexte; neben den chronologischen Logs gezielte Einträge (z. B. alle abgelehnten Beziehungen, Gegenstände); optisch deutlich hübscher. Heute muss man viel lesen, bevor man findet, was man sucht; künftig soll man das Relevante schnell finden. Dafür eine eigene Story.

### Open

- Reihenfolge der Ansichten und Gestaltung, siehe Head.

## 2026-12-21 — Umsetzung (Mock-up freigegeben)

### Discussed

- Der Owner hat das Mock-up freigegeben und die Umsetzung beauftragt. Zerlegung in kleine, einzeln testbare Schritte:
  1. Daten: Zahlen je Aufruf (Tokens, Modell) und je Versuch (übernommen, verworfen, Details der verworfenen Einträge) in `content_log_overview.py`, Test zuerst.
  2. Erklärtexte (`content_log_glossary.py`) mit Test gegen `InvariantCode`.
  3. Auswertungen (`content_log_insights.py`): Züge mit Kennzahlen, Verworfenes mit Filtern und Zählungen, Aufrufe, Textraster je Zug; Test zuerst.
  4. JSON-Endpunkte in `content_log_web.py`, Test zuerst (auch ohne Betriebslog und Analysedatei).
  5. Oberfläche in `content_log_web.html` (Reiter, Sprünge, Leser, Hovertexte), geprüft mit Playwright gegen erfundene Logs.
  6. Doku `docs/tools/content-log-web.md`, neue Screenshots aus erfundenen Logs, Backlog.

### Decided

- Umgesetzt wie freigegeben. Die chronologische Ansicht bleibt als fünfter Reiter mit `j`/`k`, `/` und 3-s-Neuladen.
- Nicht aus den Logs ableitbar, daher „–“ oder „alle“: die Zahl der übernommenen Änderungen bei Zügen ohne Verwurf (nur `proposal_partially_approved` trägt sie); eine echte Zeitüberschreitung (angezeigt wird „Zeitlimit“ nur bei `finish_reason=length`); die genaue Zugdauer (angezeigt wird die Spanne der Logeinträge).

### Open

- Abnahme durch den Owner mit echten Logs (Status Awaiting confirmation).

## 2026-12-21 — Namen, Zugnummer und Zug-Detailseite

### Discussed

- Owner-Freigabe für Teil A (Backend-Log) und Teil B (Viewer). Bindende Logregel: Prompts, Story- und Modelltexte sowie Namen nie in Betriebslog oder Analysedatei, nur in die Inhaltsdatei.

### Decided

- `turn_number` (`current_turn_sequence + 1`) steht als Zahl in `play_story_turn.start`; im Log-Kontext nicht, weil die Application `utils.logging` nicht importieren darf (Architektur Regel 11). Der Start-Trace läuft jetzt nach dem Laden des Spiels, damit die Zahl bekannt ist.
- Der Spielname steht nur als Inhaltseintrag `game_run.name` (`run_id`, `name`): je Zugstart, beim Bestätigen des Spielstarts und je Szenenbild-Anfrage. Test belegt: nie im Betriebs-/Analysekanal.
- Viewer: Namen-Labels in allen Reitern (Fallback auf ID-Labels für alte Logs), Zug-Detailseite mit `#zug=`-Hash, Status von Spielstart/Szenenbild aus den Aufrufen, deutsches Dezimalkomma, ein Dauerformat.
- Ein Spielstart hat beim Aufruf noch keinen Lauf; er wird über `proposal_id` der Analysedatei mit der Bestätigung verknüpft, ein nie bestätigter behält die ID-Bezeichnung.

### Open

- Abnahme durch den Owner mit echten Logs (Status bleibt Awaiting confirmation).
