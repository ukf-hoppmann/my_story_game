# TASK-036 — Leere `continuation_options` zulassen statt den ganzen LLM-Call scheitern zu lassen

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt; Diagnose-Logging (A), Log-Auswertung und leere `continuation_options` (B) sind umgesetzt. (2026-12-25)
- Next step: Keiner; an der Zuverlässigkeit der Extraktion arbeiten `TASK-083` und `STORY-024` weiter. (2026-12-25)
- Open:
  - Vorschlag C, Wiederholungsversuch: Für die Erzählung gibt es keinen. Die geteilte Zug-Extraktion wiederholt einen gescheiterten Teil einmal (`TASK-055`) (2026-12-25)
  - Vorschlag D, automatisch N Züge spielen: gibt es nicht. `tools/extraction_bench` (`STORY-020`) spielt nur gespeicherte Extraktionen nach (2026-12-25)
  - Der Bildadapter (`scene_image_adapters.py`) schreibt weiter keinen Fingerabdruck (2026-12-17)
- Decided:
  - Das Betriebslog enthält nie Prompts oder Modelltext (2026-12-17)
  - Kein Auszug der Modellantwort; stattdessen ein Struktur-Fingerabdruck ohne Inhalt (2026-12-17)
  - Prompts und Rohantworten stehen nur im Profil `debug`, in der eigenen Datei `story-game.content.jsonl` (`STORY-019`) (2026-12-25)
  - Logging im Provider-Client und in den Adaptern verletzt keine Architekturregel (llm-integration §4: Client besitzt die technische Kommunikation) (2026-12-17)
  - Leere `continuation_options` sind auf Contract-Ebene zulässig; Architekturregel §5/§5a („MAY“) stimmt damit überein (2026-12-17)
- References: `TASK-033` (Herkunft); `TASK-042`, `TASK-055`, `TASK-083` (Extraktion); `TASK-057`/`TASK-059` (Hintergrund-Zug); `STORY-019`, `STORY-020`; `docs/techdocs/operations/logging.md`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (59e924c8c2f0)

## 2026-12-17 — Abbrechende Züge trotz qwen4

### Discussed

- Anlass: Der Eigentümer erlebt mit `qwen4-35b-a3b-abliterated` weiterhin Züge, die abbrechen und wiederholt werden müssen; für echte Spieler ein Ausstiegsgrund.
- Herkunft von TASK-036: Beim Abschluss von `TASK-033` aufgefallen, dass `StoryGenerationData`/`InitialStoryText` leere `continuation_options` mit `ValueError` ablehnen, strenger als `llm-integration.md` §5/§5a („MAY also contain“). Es war eine Vermutung, keine beobachtete Fehlerursache; weitere Notizen gab es nicht.
- Ein Zug hat mehrere Bruchstellen: (1) Erzählung: striktes JSON, `narration` nicht leer, mindestens eine Option, Abschneiden am Ausgabelimit (`finish_reason=length`), Zeitlimit 600 s; (2) Extraktion: großes striktes Schema, häufigster Kandidat bei lokalen Modellen; (3) Freigabe: `proposal_rejected` bei ungültigen Änderungen (unbekannte Referenzen werden seit `TASK-042`-Übergangslösung nur einzeln verworfen); (4) Commit: `revision_conflict`. Kein Schritt wird automatisch wiederholt.
- Vorhandenes Logging: Im prod-Modus schreibt der Server `logs/story-game.log` (rotierend) mit `model_call_failed` (task, error_kind, Meldung), `proposal_rejected` (reason), `revision_conflict`; die fehlgeschlagene Eingabe steht mit Art und Meldung in der Datenbank (Status `failed`). Damit ist erkennbar, welcher Schritt scheitert.
- Lücke: Bei `INVALID_RESPONSE` verwerfen die Adapter den eigentlichen Grund (`except ValueError` ohne Details, z. B. lmstudio/adapter.py); die Meldung ist generisch („keine gültige Story-Prosa“). Die Rohantwort wird nur im debug-Modus geloggt, der zugleich alle Prompts protokolliert.
- Vorschläge A–D (siehe Open), empfohlene Reihenfolge: zuerst A plus Auswertung des vorhandenen Logs, dann anhand der Daten B und/oder C; D als Maßstab, ob eine Änderung die Zuverlässigkeit wirklich verbessert.

### Decided

- Noch nichts.

### Open

- Welcher Schritt scheitert (Log-Auswertung durch den Eigentümer).
- Ob die Vorschläge A–D umgesetzt werden und in welchen Items (TASK-036 erweitern oder neue Tasks).

## 2026-12-17 — Fehler „leere Antwort“ und Logging-Umfang

### Discussed

- Beobachtet: Ein Zug endet mit „Fehler: Der Provider hat eine leere Antwort geliefert.“ Die Meldung kommt aus `OpenAiCompatibleClient._parse_response`, also aus der Transportschicht, für jeden Aufruf-Typ (Erzählung, Extraktion, ...). Welcher Schritt es war, steht im vorhandenen Log in `model_call_failed` (Feld `task`).
- Vermutung: Qwen-Denkmodelle schreiben ihr Nachdenken in `reasoning_content`; endet die Antwort während des Denkens am Token- oder Kontextlimit, ist `content` leer. Der Client prüft „leer“ vor `finish_reason == "length"`, meldet ein Abschneiden also als „leere Antwort“. Nicht belegt; das Logging soll es zeigen.
- Weitere verschluckte Gründe: Bei HTTP-Fehlern verwirft `_error_for_status` den Fehlertext des Providers; bei ungültigem JSON verwerfen die Adapter den Validierungsfehler.
- Logging-Umfang ohne Prompts: je Aufruf eine Zeile mit Aufruf-Typ, Modell, Dauer, HTTP-Status, `finish_reason`, Token-Zahlen, Länge von Antwort und Denkteil, Ergebnis; im Fehlerfall zusätzlich Fehlertext des Providers bzw. Validierungsfehler (Feld und Fehlerart, ohne Werte); `run_id`/`input_id` über structlog-Kontext.
- Messskript: Es würde automatisch über die HTTP-API spielen (Eingabe absenden, Status abfragen, z. B. ersten Vorschlag als nächste Eingabe nehmen) und eine Zusammenfassung ausgeben; die Details stehen dann ohnehin im Server-Log. Ohne Skript liefert normales Spielen dieselben Logzeilen, nur langsamer.

### Decided

- Alles Nötige wird geloggt, aber nie Prompts.
- B wird umgesetzt, sobald das Logging steht (billig, löst einen Teil, stört nicht).

### Open

- Auszug der Modellantwort im Fehlerfall ja/nein.
- Item für das Logging (TASK-036 erweitern oder eigener Task).

## 2026-12-17 — Fingerabdruck statt Antwort-Auszug, Messung

### Discussed

- Der Eigentümer will aussagekräftige Logs, aber weder Prompts noch Storytext, auch keinen Auszug.
- Möglich ist ein Struktur-Fingerabdruck der Antwort: Längen, erstes/letztes Zeichen als Klasse, Vorkommen von `<think>`-Tags und Codeblöcken, JSON-Fehlerart und Position im Verhältnis zur Länge, vorhandene/fehlende/zusätzliche Schlüsselnamen, Anzahl und Länge der Felder bzw. Listeneinträge, Pydantic-Fehler nur mit Feldpfad und Fehlerart (ohne Eingabewerte).
- Messskript: Ein Zug dauert lokal 1-2 min, 50 Züge also 1-2 h. Günstiger ist eine Log-Auswertung, die aus dem normalen Spielen Fehlerquoten, Dauer und Token je Aufruf-Typ und Modell zusammenfasst. Das automatische Spielskript bleibt eine Option für gezielte Modellvergleiche (z. B. über Nacht).

### Decided

- Open vom 2026-12-17 (Antwort-Auszug) erledigt: kein Auszug, stattdessen Fingerabdruck.

### Open

- Log-Auswertung als Teil des Logging-Tasks oder getrennt.

## 2026-12-17 — Umsetzung Logging und leere Optionen

### Discussed

- Umgesetzt in Abschnitten, je mit eigenem Test: (1) `llm.call` je Aufruf im `OpenAiCompatibleClient`, (2) `llm.response_invalid` als gemeinsame Hilfsfunktion `response_fingerprint.py`, von allen 15 Adaptern (LM Studio, Groq, Gemini) genutzt, (3) `run_id`/`input_id` per `bound_contextvars` in `BackgroundTurnRunner`, (4) Auswertung `tools/llm_log_report.py`, (5) Techdocs `operations/logging.md`, (6) leere `continuation_options` (Contracts, Wire-Beschreibung, Interface-Doc; API-Schema und Play-UI akzeptierten die leere Liste bereits, dazu Tests).
- Bugfix: `finish_reason == "length"` wird jetzt vor der Leer-Prüfung ausgewertet; ein beim Nachdenken abgeschnittener Aufruf wird als `incomplete` statt „leere Antwort“ gemeldet.
- Datenschutz im prod-Modus: Die Zeilen enthalten nur Längen, Zähler, Zeichenklassen, JSON-Fehlerart und -position, Schlüsselnamen, Feldpfade mit Fehlertyp. Ausnahme ist der Fehlertext des Providers bei HTTP ≥ 400 (auf 500 Zeichen gekürzt), wie vom Eigentümer gewünscht. Tests prüfen, dass kein Prompt-/Modelltext in den Einträgen steht.
- Nicht-Pydantic-`ValueError` aus Contracts wird nur mit Klassenname geloggt, nicht mit Meldung (Meldungen könnten Werte enthalten).
- Der Bildadapter nutzt eine andere Antwortform und wurde nicht angefasst.
- Architekturregel: kein Konflikt gefunden (Logging im Provider-Client ist „technische Kommunikation“, Fingerabdruck liegt in Infrastruktur).

### Decided

- Siehe Kopf; Status auf `Awaiting confirmation`.

### Open

- Wirkung am echten LM-Studio-Lauf prüfen (Eigentümer).

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung und auf die Log-Prüfung durch den Owner.
- Offen vom 2026-12-17 (welcher Schritt scheitert, Wirkung am echten LM-Studio-Lauf) erledigt: Die Logs des Owners sind ausgewertet. Es scheiterte die Extraktion bzw. ihre Freigabe, nicht die Erzählung (`TASK-083`, `TASK-081`, Tagesbericht 2026-12-21).
- Überholt: „der debug-Modus bleibt unverändert“. Das Logging ist seit `STORY-019` in Betrieb, Analyse und Inhalt getrennt.
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
