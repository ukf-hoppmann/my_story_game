# TASK-083 — Extraktion zuverlässiger machen: Befunde sammeln und Lösung planen

## State

- Goal/Status: Sammelstelle für Befunde zur Zug-Extraktion; Planung noch nicht begonnen. (2026-12-18)
- Next step: Varianten mit dem Vergleichs-Tool (`STORY-020`) messen, dann entscheiden. (2026-12-18)
- Open:
  - Woran hängt das lange Denken: Regeln, Bezüge, Belege oder Schleifen? (2026-12-18)
  - Wie stark würde ein auf Erwähntes zugeschnittener Weltausschnitt schrumpfen, und würde etwas Benötigtes fehlen? (2026-12-18)
  - Belege behalten, kürzen oder weglassen? Nur nach Vergleich auf denselben Zügen entscheiden. (2026-12-18)
- Decided:
  - Der Denkmodus bleibt an; ohne Denken werden die Texte abgehackt. (2026-12-18)
  - Mehr Kontext in LM Studio ist keine Lösung, sondern eine Krücke. (2026-12-18)
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
- References: STORY-020, STORY-019, TASK-055, TASK-026, TASK-078, TASK-081

State confirmed after entry 2026-12-18 — Überlegungen zu Lösungsansätzen (d06afa5a3ef7)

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

## 2026-12-18 — Befunde aus `llm.reasoning_shape` (TASK-084), Läufe ab 17 Uhr

### Befunde

- Quelle: `story-game.log` und `story-game.debug.jsonl` des Owners, Modell `qwen4-35b-a3b-abliterated`; der Owner hat für die letzten zwei Züge das Limit erhöht (Test, keine Lösung).
- Mit 8192 Token brechen weiter alle Extraktionen ab (`90f07431…`, `e0591751…`): Denken ca. 6400 Token, 24.000–25.000 Zeichen, Antwort 0 Zeichen.
- Mit höherem Limit gelingen beide Extraktionen, brauchen aber das Doppelte:
  - `46ef21fc…`: Denken 11.605 Token (45.000 Zeichen, 653 Sätze), 534 s; Ergebnis 11 kleine Änderungen (1 neuer Gegenstand, 2 Zustands-Updates, 1 Ort, 6 Fakten, Szene), alle Belege wörtlich gefunden.
  - `e52f402e…`: Denken 12.885 Token (49.000 Zeichen, 833 Sätze), 584 s; Ergebnis 9 kleine Änderungen, alle Belege gefunden.
  - Ein Zug dauert damit gut 11 Minuten (Story 1–2 min, Extraktion 9–10 min). Durchsatz lokal ca. 24 Token/s: jede gesparte Token-Menge ist direkt Zeit.
- Keine Schleife: Wiederholungsanteil nur 5–12 % (ein Viertel bis 24 %), wiederholte 8-Wort-Folgen 5–9 %.
- Stattdessen sehr gründliches Abarbeiten: Handles 106–229 Erwähnungen, aber nur 27–28 verschiedene, also im Schnitt jeder Eintrag des Weltausschnitts 4–8 Mal; Fakten (`f`) 48–74 Erwähnungen. Das Modell geht offenbar die ganze Weltliste Eintrag für Eintrag durch, obwohl die Erzählung nur 2–5 Entitäten erwähnt.
- Viel Abwägen: Umdenk-Wörter 150–313 je Extraktion (`hmm` bis 156, `but` bis 84); beim Story-Aufruf 7–29.
- Am häufigsten genannte Schema-Teile im Denken: `evidence` (8–39), `description` (4–14), `scene` (bis 11), `entity_updates`, `local_ref`.
- Story-Aufrufe sind unauffällig: Denken 1.000–1.800 Token, keine Wiederholung, 60–110 s.

### Bewertung (Vorschlag, nicht entschieden)

- Hauptkosten: der volle Weltausschnitt (8 Entitäten, 8 Beziehungen, bis 20 Fakten), den das Modell vollständig gegen die Erzählung prüft. Zuschneiden auf Erwähntes plus direkte Nachbarn sollte das Denken stark verkürzen.
- Aufgabe umdrehen: zuerst aus der Erzählung die Änderungen sammeln, dann nur diese den Handles zuordnen, statt jede Weltzeile einzeln zu prüfen.
- Belege sind nicht die Hauptlast, aber ein häufiges Thema; Vergleich weiter offen.

## 2026-12-18 — Überlegungen zu Lösungsansätzen

### Discussed

- **Weltausschnitt zuschneiden (ohne LLM):** Die vorhandene Namenserkennung `ResolveMentionedEntities` (Label und Aliase als ganze Wörter, deutsche Endungen, ohne Artikel, rät nicht) findet, was die Erzählung nennt. Vorschlag für den Ausschnitt: Spielerfigur, aktueller Ort, alle genannten Einträge, deren direkte Beziehungen samt Ziel, Fakten nur zu diesen; die übrigen Einträge nur als kurze Namensliste (Handle, Name). Grenzen: Pronomen (meist harmlos), Umschreibungen ohne Alias („der Alte“), Gruppen, Gegenstände mit anderem Namen. Geschätzt 8–12 statt 27–36 Einträge.
- **Aufgabe umdrehen:** Heute „prüfe den Text gegen die Welt“, das Modell arbeitet die Weltliste ab (27 Handles je 4–8×, über 150× „hmm“). Umgedreht: erst Ereignisse aus der Erzählung sammeln, dann nur diese Handles zuordnen, dann antworten. Aufwand hängt dann vom Text ab (3–10 Ereignisse), nicht von der wachsenden Welt. Kann ein reiner Prompt sein; optional ein Ereignis-Feld im Schema.
- **Nachschlagewerk (Idee des Owners):** zweistufig. Schritt 1: Modell bekommt Erzählung und ein Register (je Eintrag Handle, Name, Aliase), zerlegt die Story in Ereignisse und nennt die betroffenen Handles; löst so auch Umschreibungen. Nachschlagen ohne Modell: volle Einträge nur für diese Handles plus Treffer der Namenserkennung, Spielerfigur und Ort. Schritt 2: Änderungen aus Ereignissen und den wenigen vollen Einträgen. Echtes Tool-Calling mit Rückfragen des Modells eher nicht (lokal langsamer und unzuverlässiger).
- **Umschaltbar im Spiel:** Architektur `prompt-profile` Regel 4 erlaubt für die Extraktion nur `extraction.combined`. Ein Umschalter braucht eine Regeländerung mit Freigabe des Owners; erst nach dem Vergleich.
- **Vergleich:** Im Spiel nicht fair (jeder Versuch hat neuen Story-Text). Deshalb ein eigenständiges Vergleichs-Tool, das gespeicherte Züge mit allen Varianten nachspielt.

### Decided

- Erst vergleichen, dann entscheiden; Vergleichs-Tool als eigene Story (2026-12-18).

## 2026-12-18 – Denken pro Anfrage abschaltbar (Test beim Owner)

LM Studio, Modell `qwen4-35b-a3b-abliterated`, Mini-Frage ohne Story-Text, Denken in LM Studio an:

| Anfrage | Denk-Tokens | Denktext (Zeichen) |
|---|---|---|
| ohne Schalter | 80 | 190 |
| `"reasoning_effort": "none"` | **0** | **0** |
| `"chat_template_kwargs": {"enable_thinking": false}` | 71 | 142 |
| `/no_think` im Prompt | 44 | 141 |

Nur `reasoning_effort` greift. Groq und Gemini nutzen denselben Parameternamen (Wertebereich je Anbieter verschieden). Das Spiel sendet heute keinen solchen Parameter.

Idee: eine Einstellung „Denken“ pro Aufgabe in den Modelleinstellungen, z. B. Erzählung an, V3 Schritt 1 aus, Zuordnung an. Vorher im Vergleichs-Tool messen (`--reasoning none|low|…` je Schritt). Ergebnis des Laufs ohne Denken (anderer Zug, 736 Zeichen): 51–108 s statt 410–466 s, aber starke Abweichungen zwischen den Varianten (V3 mit V0: 8 gleich, 19 abweichend) und eine Ablehnung `located_in_duplicate`. V3 Schritt 1 ohne Denken: 24 s, 6 Ereignisse, keine unbekannten Handles.
