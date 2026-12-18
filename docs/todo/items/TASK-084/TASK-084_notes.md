# TASK-084 — Denken der Modellaufrufe textfrei messen

## State

- Goal/Status: Umgesetzt und getestet, wartet auf Bestätigung. (2026-12-18)
- Next step: Owner prüft und bestätigt; Marker-Wörter mit echten Daten nachschärfen. (2026-12-18)
- Open:
  - Liste der Marker-Wörter mit echten Daten nachschärfen (2026-12-18)
- Decided:
  - Messung im Client vor dem Parsen, damit abgebrochene Aufrufe mitgemessen werden. (2026-12-18)
  - Nur Zahlen, Hashes, eigene Schema-Schlüssel, feste Marker und Handles; kein Text. (2026-12-18)
- References: TASK-083, STORY-019, TASK-076, TASK-078

State confirmed after entry 2026-12-18 — Plan (479e433d057d)

## 2026-12-18 — Plan

### Discussed

- Der Owner will den Denkmodus behalten und keinen größeren Kontext als Lösung; zuerst soll sichtbar werden, woran das lange Denken hängt.
- Das Denken der Testläufe ist nicht zum Teilen geeignet; deshalb eine textfreie Messung im Analyse-Log.

## 2026-12-18 — Umsetzung

### Umgesetzt

- `reasoning_shape.py` (neben `request_shape.py`): `measure_reasoning` (rein, zählt), `trace_reasoning_shape` (liest `reasoning_content`, sonst `reasoning`, schreibt `llm.reasoning_shape` in den Analysekanal, DEBUG), `schema_property_names`. Aufruf im Client direkt nach `_response_metrics`, vor `_parse_response`; bei `finish_reason: length` mit leerem `content` entsteht die Zeile, der `INCOMPLETE`-Fehler bleibt.
- `tools/llm_log_report`: Option `--analysis` (Default `Backend/logs/story-game.debug.jsonl`, rotierte Dateien wie bisher), Abschnitt „Denken (llm.reasoning_shape)“ je `schema_name` (ohne Schema: `unstructured`). Fehlt die Datei oder hat sie keine solchen Zeilen, entfällt der Abschnitt.
- Doku: `logging.md` (Zeile und Report), Katalog `catalog-infrastructure.md`.

### Entscheidungen

- Sätze: Trennung nach `.`, `!`, `?` plus Leerraum oder Zeilenumbruch; Normalisierung klein und Leerraum zusammengefasst; Vergleich über SHA-256, Hashes werden nicht geloggt.
- Viertel nach Zeichenposition des Satzbeginns bzw. des Handles; `repeated_share` je Viertel gegen alle früheren Sätze des ganzen Textes (eine Schleife im letzten Viertel zeigt sich so deutlich).
- `json_drafts` ist eine Zahl: das Maximum aus Zeilen, die mit `{` beginnen, und dem ersten Schema-Schlüssel in Anführungszeichen (vermeidet Doppelzählung desselben Entwurfs).
- `schema_keys`: Zählung auf Wortgrenzen (`[A-Za-z0-9_]`), Groß-/Kleinschreibung wie im Schema; kurze Schlüssel wie `id` können auch normale Wörter treffen, das ist nur eine Zahl. Bei Schlüsseln, die ein Wort des Denktexts sein könnten, bleibt es beim Schemanamen, nie beim Text.
- Marker-Wörter (Konstante `REVISION_MARKERS`): `wait`, `but`, `actually`, `hmm`, `however`, `alternatively`, `warte`, `aber`, `moment`, `doch`, `eigentlich`, `allerdings`; `by_word` nur mit Anzahl > 0. Nachschärfen mit echten Daten bleibt offen.
- `tokens` = `usage.completion_tokens_details.reasoning_tokens`, sonst `null`.
- Report: Quartalsverlauf als Mittel je Viertel (Wiederholungsanteil und Handles), `schema_keys` als Summe der Vorkommen, fünf häufigste.
- Konservativ weggelassen: keine Beispiele, keine Hashes, keine Namen unbekannter Schlüssel.

### Tests

- Neu: `Backend/tests/infrastructure/llm/openai_compatible/test_reasoning_shape.py` (12: Zählung, Wiederholung, Schleife im letzten Viertel, Shingles, verschachteltes Schema, Handles, Marker, JSON-Entwurf, `length` mit leerem `content`, Fallback `reasoning` / keine Zeile, Wächtertest mit Namen), `tools/tests/test_llm_log_report.py` (+2).
- Backend: 1370 bestanden, 111 übersprungen (PostgreSQL ohne DSN). Tools: 40 bestanden. Kein Lauf gegen ein echtes Modell.

## 2026-12-18 — Prüfung und Merge

### Done

- Prüfung in der Hauptsession: Ergänzt, dass `trace_reasoning_shape` ohne Analyse-Schreiber (Profil `prod`) nichts misst; Test dazu. Backend 1371 bestanden, 111 übersprungen (PostgreSQL ohne DSN); `tools/tests` 40 bestanden.
- Probelauf mit synthetischem Denktext mit Schleife: Zeile und Report zeigen die Schleife (Wiederholungsanteil je Viertel 0.50 → 1.00), kein Wort des Denktexts in der Zeile.
- Nicht geprüft: echte Modellantworten; das folgt mit den nächsten Debug-Läufen des Owners.
