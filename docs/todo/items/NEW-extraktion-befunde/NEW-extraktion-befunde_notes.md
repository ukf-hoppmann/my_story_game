# NEW-extraktion-befunde — Extraktion zuverlässiger machen: Befunde sammeln und Lösung planen

## State

- Goal/Status: Sammelstelle für Befunde zur Zug-Extraktion; Planung noch nicht begonnen. (2026-12-18)
- Next step: Weitere Befunde sammeln, zuerst textfrei messen, worüber das Modell beim Denken grübelt; optional eine teilbare Test-Story des Owners auswerten. (2026-12-18)
- Open:
  - Woran hängt das lange Denken: Regeln, Bezüge, Belege oder Schleifen? (2026-12-18)
  - Wie stark würde ein auf Erwähntes zugeschnittener Weltausschnitt schrumpfen, und würde etwas Benötigtes fehlen? (2026-12-18)
  - Belege behalten, kürzen oder weglassen? Nur nach Vergleich auf denselben Zügen entscheiden. (2026-12-18)
- Decided:
  - Der Denkmodus bleibt an; ohne Denken werden die Texte abgehackt. (2026-12-18)
  - Mehr Kontext in LM Studio ist keine Lösung, sondern eine Krücke. (2026-12-18)
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
- References: STORY-019, TASK-055, TASK-026, TASK-078, TASK-081

State confirmed after entry 2026-12-18 — Befunde aus dem Debug-Log (Lauf `71c6af0b…`) (8c0207263cbc)

## 2026-12-18 — Befunde aus dem Debug-Log (Lauf `71c6af0b…`)

### Befunde

- Quelle: `story-game.log` und `story-game.debug.jsonl` vom 2026-12-18, Modell `qwen4-35b-a3b-abliterated` (LM Studio), Extraktion mit `temperature` 0.3, `with_evidence: true`.
- Story-Aufrufe gelingen immer (ca. 45–110 s, Denken ca. 550–1800 Token).
- Zug-Extraktion: 6 von 7 Versuchen seit 13 Uhr brechen mit `finish_reason: length` ab (`error_kind: incomplete`); `total_tokens` jeweils genau 8192.
  - Eingabe nur ca. 1800 Token: Systemprompt 2164 Zeichen, Weltausschnitt ca. 3370 Zeichen (8 Entitäten, 8 Beziehungen, 20 Fakten, `truncated: true`), Erzählung 820–1200 Zeichen.
  - Denken ca. 5300–6400 Token (ca. 20.000–25.000 Zeichen), Antwort meist 0 Zeichen; Dauer jeweils gut 4 Minuten.
  - Einziger Erfolg (`call_id` `243b8ca5…`, 13:27): ohne Denken (`reasoning_tokens` 0), 68 s, Antwort 4544 Zeichen.
  - Beispiele abgebrochener Aufrufe: `c65c0755…`, `9a144f71…`, `cececb9b…`, `cbff5351…`.
- Die Erzählung erwähnt meist nur 2–5 der 8 Entitäten im Ausschnitt (`narration_mentions`).
- 15:14: Extraktion scheitert mit HTTP 400 „predict stream timed out“ (`96fa6080…`), während parallel ein Szenenbild-Prompt lief.
- Ablehnungen vom 2026-12-17 (6× Besitz durch Nicht-Akteur, 2× Ort-Ziel, 1× Bekanntschaft) treten heute nicht auf, weil keine Extraktion bis zur Prüfung kommt; siehe `TASK-081`.
- Logging-Lücke: Scheitert ein Aufruf, steht das nur in `story-game.log`; die Analysedatei hat keine Zeile für den Fehlschlag (Kandidat für `TASK-078`).

### Ideen (noch nicht entschieden)

- Messen: textfreie Form des Denkens (Länge, Abschnitte, Anteil wiederholter Sätze über Hashes, Häufigkeit von Schema-Feldern und Handles).
- Aufgabe konkreter stellen: Prompt als Schrittfolge mit klarer Abgrenzung.
- Weltausschnitt zuschneiden: Erwähntes, Spielerfigur, aktueller Ort, direkte Nachbarn; erst messen.
- Belege vergleichen: mit, ohne, kurz.
- Aufteilen in fokussierte Aufrufe (`TASK-055`).
