# TASK-083 — Extraktion zuverlässiger machen: Befunde sammeln und Lösung planen

## State

- Goal/Status: Sammelstelle aufgelöst, vom Owner bestätigt. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open:
  - Idee ohne eigenen Task: das Denken (`reasoning_effort`) je Aufgabe einstellbar machen; das Spiel sendet den Parameter heute nicht (2026-12-26)
- Decided:
  - Abschluss bestätigt (Owner, 2026-12-26)
  - Stabile Figuren, Orte und Gegenstände ohne Dubletten und ohne Unnötiges gehen vor Steckbrief und Charakterentwicklung. (Owner, 2026-12-24)
  - Paket 1 wird die Story `STORY-024`, Paket 2 geht an `STORY-022`, Paket 3 entfällt. (Owner, 2026-12-24)
  - Der Denkmodus bleibt an; ohne Denken werden die Texte abgehackt. (2026-12-18)
  - Mehr Kontext in LM Studio ist keine Lösung, sondern eine Krücke. (2026-12-18)
  - Der Eintrag ist nur Sammelstelle, keine Umsetzung. (2026-12-18)
- References: STORY-024, STORY-020, STORY-019, STORY-022, TASK-055, TASK-079, TASK-092, TASK-095, TASK-026, TASK-078, TASK-081

State confirmed after entry 2026-12-26 — Backlog bereinigt (7e5133b892c8)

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

## 2026-12-24 — Dubletten und Belangloses: Auswertung eines ganzen Spiels (Lauf `a5e2da09…`)

### Discussed

- Quelle: Export des Owners vom 2026-12-24 (Datenbank, `story-game.log`, Analyse- und Inhaltsdatei). 10 Züge, davon Zug 9 zweimal gespielt; Logs ab Zug 5, Züge 1 bis 4 nur aus der Datenbank. Extraktion mit `gemma-4-e4b` (kleines Modell, Temperatur 0.3, kein Denken), geteilt in 3 Aufrufe (`TASK-055`, Branch `claude/busy-archimedes-cizwge`).

**Umfang**

- Am Ende 17 Entitäten, richtig wären etwa 7 (3 Figuren, 1 Ort, 3 Gegenstände).
- 14 neue Entitäten in 11 gespielten Zügen, davon 11 falsch: 3 doppelte Figuren (Spielerfigur in Zug 1, beide Nebenfiguren in Zug 9), 5 Dubletten derselben Lampe (Züge 5 bis 9), 3 Körperteile oder Griffe als Gegenstand (Züge 2 und 3).

**Ursache 1: Das Modell sieht den vorhandenen Eintrag nicht (Lampe)**

- In den Zügen 5 bis 8 fehlte die Lampe im Weltausschnitt, obwohl sie in der Datenbank stand. Aus Sicht des Modells war sie neu.
- Der Ausschnitt wird vor der Erzählung gebildet (Eingabe und vorige Erzählung, `SelectStoryTurnContext`) und unverändert für die Extraktion benutzt. Was erst die neue Erzählung nennt, fehlt.
- Der Namensabgleich (`ResolveMentionedEntities`) verlangt den ganzen Namen am Stück. Beschreibende Namen aus Adjektiv und Hauptwort treffen wegen Beugung und Umstellung nie. Auch auf die neue Erzählung angewendet, fände der heutige Abgleich die Lampe in keinem der vier Züge. Der Zeitpunkt allein ist also nicht die Lösung.
- Über Beziehungen ist sie auch nicht erreichbar: Am Ende haben 9 von 10 Gegenständen keine Beziehung. Kein Eintrag hat einen Alias.
- Folge: Ein Gegenstand ohne Beziehung mit beschreibendem Namen ist nach dem Anlegen unsichtbar und wird bei jeder Erwähnung neu angelegt.

**Ursache 2: Das Modell sieht den Eintrag und legt ihn trotzdem an (Figuren, Lampe in Zug 9)**

- Bei den beiden Nebenfiguren standen die Originale im Ausschnitt; die Beschreibung der Dublette nennt sogar das richtige Handle.
- Die Diagnose erkennt das schon (`proposal_item`: `same_name_count` 1, `same_name_as` mit dem richtigen Handle), die Freigabe nutzt es aber nicht: Nach `story-turn` Regel 4 wird alles freigegeben, was keine Invariante verletzt.
- Der Prompt-Satz „Immer anlegen: … jede benannte Figur, die im Zug handelt oder spricht, sofern noch nicht vorhanden“ begünstigt das vermutlich.
- Dubletten halten sich selbst: Gleichnamige Einträge werden immer gemeinsam ausgewählt, Änderungen und Fakten verteilen sich auf beide. Ein Fakt zur Spielerfigur hing an deren Dublette.

**Ursache 3: Verbote im Prompt wirken bei diesem Modell nicht (Belangloses)**

- Der geschärfte Prompt aus `TASK-092` war aktiv. Trotzdem 29 neue Fakten in 7 Zügen. Nach meiner Einordnung sind 15 reine Momentaufnahmen, 3 wiederholen einen brauchbaren Fakt, 4 sind Grenzfälle, 7 sind später brauchbar. Dazu kommen Körperteile als Gegenstände (Züge 2 und 3).
- 34 `entity_updates` in 7 Zügen, alle mit neuer Beschreibung: Die Grundbeschreibung einer Figur (wer sie ist) wird jeden Zug durch ihre Haltung ersetzt.
- Belege helfen nicht bei der Relevanz: Die 7 Fakten aus Zug 10 sind alle wörtlich belegt und alle belanglos. Insgesamt sind 75 von 131 Belegen nicht wörtlich, 61 davon wegen Auslassungen oder Klammern.
- Umgekehrt fehlt das Wichtigste: In welchem Verhältnis die Hauptfiguren stehen, steht in keiner Revision.

**Weitere Fehler im selben Lauf**

- Handles stehen im gespeicherten Text (am Ende 5 von 17 Entitäten, 7 von 20 Fakten). Sie gelten nur für einen Aufruf und zeigen später auf etwas anderes.
- `aliases` wird ersetzt statt ergänzt, und das Modell schickt in 34 von 34 Updates eine leere Liste. Jeder gelernte Alias wäre nach dem nächsten Update weg.
- Zug 10 legt die einzige verknüpfte Lampe still, während sie benutzt wird; derselbe Vorschlag aktualisiert sie auch.
- In den Revisionen 9 bis 12 hatte keine Figur einen Aufenthaltsort, weil `located_in` ohne neuen Ort entfernt wurde.
- Am Ende 3 doppelte Paare unter 20 Fakten.
- 20 verworfene Einträge: 7 unbekannte Handles (Beziehung und Entität verwechselt), 12 falsche Arten (z. B. Aufenthalt in einer Figur), 1 Folgeeintrag.
- Der Entitäten-Aufruf bestimmt die Dauer (31 bis 55 s, die anderen 10 bis 34 s); 70 bis 91 % seiner Antwort sind `entity_updates`.

**Vorschläge, Paket 1: Dubletten**

- M1 Ausschnitt für die Extraktion eigens bilden: nach der Erzählung, und mit einem Register aller aktiven Einträge (Handle, Name, Art, Aliase); volle Zeilen nur für Genanntes und dessen Nachbarn. Im Beispiel 16 Einträge mit rund 400 Zeichen. Behebt Ursache 1 unabhängig vom Namensabgleich. Braucht bei langen Spielen eine Obergrenze. Entspricht dem Register aus V2/V3 (`STORY-020`).
- M2 Namenssperre in der Freigabe, ohne Modell: Neue Figur mit Name oder Alias einer vorhandenen wird nicht angelegt, sondern auf diese umgeleitet; ihre Beziehungen und Fakten bleiben. Hätte 3 von 3 doppelten Figuren verhindert. Nachteil: Zwei Figuren mit gleichem Namen kann ein Zug nicht mehr anlegen.
- M3 Feld `same_as` je neuer Entität, vor dem Namen: Das Modell muss ein Handle aus dem Register nennen oder „keins“. Bei einem Handle wird umgeleitet. Für Gegenstände, deren Name wechselt; Wirkung nur messbar, nicht vorhersagbar.
- M4 Aliase nur ergänzen, nie leeren. Der Name einer umgeleiteten Dublette wird Alias, der Namensabgleich lernt so mit.
- Ein gleiches Hauptwort (z. B. „Lampe“ in „Wandlampe“) erkennt nachgerechnet 5 von 5 Lampen-Dubletten, schlägt aber auch bei Verschiedenem an (Einzelstück gegen Stapel). Deshalb nur als Verdacht im Log und für den Ausschnitt, nicht zum automatischen Zusammenführen.

**Vorschläge, Paket 2: Nur Relevantes**

- M5 `description` aus den `entity_updates` nehmen: Die Beschreibung sagt, wer oder was etwas ist, und bleibt; Momentanes gehört in Zustände. Spart zugleich Zeit im langsamsten Aufruf.
- M6 Einordnen statt verbieten: Je Fakt und Zustand ein Pflichtfeld für die Dauer (`moment`, `scene`, `lasting`). Die Anwendung verwirft `moment`; `scene` passt zu `TASK-095`. Annahme: Ein kleines Modell ordnet zuverlässiger ein, als es weglässt; vorher messen.
- M7 Prüfregeln ohne Modell in der Freigabe: gleiche Fakten nicht doppelt, Handles im Text durch den Namen ersetzen, Körperteile einer Figur nicht als Gegenstand, Stilllegen verwerfen, wenn derselbe Vorschlag den Gegenstand aktualisiert, `located_in` nicht ersatzlos entfernen, solange die Figur in der Szene vorkommt.
- M8 Erlaubte Handles als Auswahlliste ins Antwortschema, je Feld nach Art. Hätte die 7 unbekannten Handles und einen Großteil der 12 falschen Arten verhindert.

**Vorschlag, Paket 3: Bestehende Spiele**

- M9 Zusammenführen vorhandener Dubletten (Beziehungen und Fakten umhängen, Dublette stilllegen). Paket 1 verhindert nur neue. Braucht eine eigene Domänenoperation.

**Verworfen oder nachrangig (Empfehlung)**

- Nur den Prompt weiter schärfen: Die Regeln standen schon drin.
- Automatisch nach Ähnlichkeit zusammenführen: führt Verschiedenes zusammen und ist nicht erklärbar.
- Nur ein größeres Modell: Ursache 1 bliebe, und die Extraktion dauerte wieder Minuten.
- Nur alle paar Züge extrahieren: Relevanz wäre leichter zu beurteilen, ändert aber den Zugablauf; erst nach Paket 1 und 2 prüfen.

**Prüfen**

- M2, M4 und M7 lassen sich ohne Modell mit den geloggten Antworten dieser 7 Extraktionen testen.
- M1, M3, M5, M6 und M8 brauchen das Vergleichs-Tool mit dem echten Modell. Dafür fehlen Kennzahlen: Dubletten, neue Entitäten und neue Fakten je Zug.

**Regeln**

- M2, M6 und M7 ändern `story-turn` Regel 4 („Everything else is approved“). M2 berührt außerdem `llm-integration` §6 (gleichnamige Entitäten sind erlaubt). Beides braucht die Freigabe des Owners. M1 passt nach meiner Lesart zu den heutigen Regeln.

### Decided

- Noch nichts.

### Open

- Siehe Kopf. Empfohlene Reihenfolge: Paket 1, dann M5 bis M8, dann M9.

## 2026-12-24 — Priorität des Owners und Vorschlag für den Schnitt

### Discussed

- Der Owner findet die drei Pakete gut und will sie festhalten. Wichtiger als der Steckbrief (`TASK-079`) ist ihm, dass Figuren, Szenen und Gegenstände stabil bleiben, nicht mehrfach auftauchen und nichts Unnötiges gespeichert wird.
- Die Beschreibung ist absichtlich überschreibbar: Eine Figur soll sich im Lauf des Spiels verändern können. Das ändert M5: Die Beschreibung wird nicht für immer gesperrt, nur ein einzelner gewöhnlicher Zug ersetzt sie nicht mehr. Wie Veränderung aussehen kann, steht in `TASK-079`.
- M2 genauer, weil der Owner auch Orte und Gegenstände nennt: Figuren und Orte mit gleichem Namen gelten als dieselben. Gegenstände mit gleichem Namen auch, außer der vorhandene gehört schon jemand anderem. Gegenstände mit abweichendem Namen decken nur M1 und M3 ab.

**Vorschlag für den Schnitt**

- Neue Story unter `EPIC-002` für Paket 1, Reihenfolge:
  1. Kennzahlen im Vergleichs-Tool: Dubletten, neue Entitäten, neue Fakten je Zug; Ausgangswert messen.
  2. Namenssperre und ergänzende Aliase in der Freigabe (M2, M4), Test mit den geloggten Antworten.
  3. Ausschnitt nach der Erzählung mit Register (M1).
  4. Feld `same_as` (M3), nur wenn die Messung nach Schritt 3 noch Dubletten zeigt.
  5. Vorhandene Dubletten zusammenführen (Paket 3, M9), nicht erforderlich für die Story.
- Paket 2 unter `STORY-022`, weil deren Ziel schon lautet, nur zu sammeln, was zählt: Beschreibung schützen (M5), Einordnung nach Dauer (M6), Prüfregeln und Auswahllisten (M7, M8).

**Vorschlag für die Regeländerung (`story-turn` Regel 4, Ergänzung)**

> A new entity that names an existing active one of the same kind (label or alias, ignoring case) is not created: everything referring to it is redirected to the existing entity, and its other names are added as aliases. An item is redirected only if the existing one is not possessed by someone else. A redirect is reported like a dropped item.

- Dazu ein Satz in `llm-integration` §6: Gleichnamige Entitäten bleiben in der Domäne erlaubt, ein Zug legt aber keine an.

### Decided

- Stabilität geht vor Steckbrief und Charakterentwicklung (Owner, 2026-12-24).

### Open

- Schnitt und Regeländerung bestätigen; Basis `TASK-055` oder `main`.

## 2026-12-24 — In Items überführt

### Discussed

- M1 `TASK-099`, M2 und M4 `TASK-098`, M3 `TASK-100`, Messung `TASK-097` (alle unter `STORY-024`).
- M5 `TASK-101`, M6 `TASK-095`, M7 `TASK-102`, M8 `TASK-103` (alle unter `STORY-022`).
- Korrektur zu M8: Die Auswahlliste hätte sicher nur 4 der 20 verworfenen Einträge verhindert, nicht alle unbekannten Handles. In Beziehungen darf auch ein neuer Name stehen.

### Decided

- Schnitt und Namensregel bestätigt; die Regel steht in `story-turn` Regel 4 und `llm-integration` §6 (Owner, 2026-12-24). Open from 2026-12-24 (Schnitt, Regeländerung) resolved.
- M9 (Zusammenführen vorhandener Dubletten) entfällt: Das Spiel ist im Aufbau, die Datenbank kann geleert werden (Owner, 2026-12-24).

### Open

- Basis `TASK-055` oder `main`: weitergeführt in `STORY-024`.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Dubletten und Belangloses sind in `STORY-024` und `STORY-022` überführt.
- Open from 2026-12-18 (Woran hängt das lange Denken?) resolved: entfällt. Die Messungen betrafen ein anderes Modell; das heutige Extraktionsmodell lief in den Testspielen ohne Denken.
- Open from 2026-12-18 (Belege behalten, kürzen oder weglassen?) resolved: Belege bleiben, wie sie sind; einen Anlass für die Messung gibt es nicht mehr.

### Decided

- Der Sammel-Eintrag wird geschlossen (Owner).

### Open

- Die Idee, das Denken je Aufgabe einstellbar zu machen (Messung in diesen Notizen), hat keinen eigenen Task. Bei Bedarf neu anlegen.
