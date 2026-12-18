# STORY-016 — Storyzug im Hintergrund, Eingabe geht nie verloren

## State

- Goal/Status: Abgeschlossen: alle drei Pflicht-Tasks umgesetzt, verifiziert und bestätigt (2026-12-18).
- Next step: Keiner; der Browser-Check gegen ein laufendes Backend steht aus.
- Open:
  - Browser-Check gegen laufendes Backend steht aus (2026-12-17)
- Decided:
  - Variante B: Eingabe wird im Backend gespeichert, nicht nur im Browser (2026-12-17)
  - Zug läuft im Hintergrund, Frontend bekommt 202 mit Eingabe-ID und fragt den Status ab (2026-12-17)
  - Bereits gespeicherte Eingaben werden nie doppelt gespeichert (2026-12-17)
  - Timeout eines LLM-Aufrufs wird als eigene Warnung mit Zeitlimit angezeigt (2026-12-17)
  - Kein eigener Retry-Button; Wiederholen läuft über „Ab hier neu erzählen“ (2026-12-17)
- References: `TASK-056`, `TASK-057`, `TASK-058`, `TASK-059`, `STORY-017`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (2af7a98a2ecf)

## 2026-12-17 — Eingabe sichern und Hintergrund-Zug

### Discussed

- Heute: ein Zug wird erst nach allen LLM-Aufrufen in einem Commit gespeichert; bei einem Fehler ist alles weg, auch die Eingabe (Persistenz-Regel 2). Im Frontend liegt die Eingabe nur im React-State und geht beim Neuladen verloren.
- Optionen für die Eingabe: A im Browser (`localStorage`, regelkonform, kein Schutz bei Gerätewechsel) oder B im Backend (verlangt Regeländerung).
- Timeouts: nginx 600 s pro Request, LM Studio 600 s pro LLM-Aufruf, Groq/Gemini 60 s, Browser keins. Nach Aussage des Eigentümers war das nicht die Ursache seines Verlusts (Antworten deutlich unter 10 min); eine Timeout-Warnung soll es trotzdem geben.
- Hintergrund-Zug statt langem Request: das asynchrone Muster liegt zwischen Frontend und Backend; der LLM-Aufruf selbst bleibt ein blockierender Aufruf im Hintergrund-Thread.

### Decided

- Variante B, Begründung: Eingabe soll auch Neuladen, Gerätewechsel und Abstürze überleben.
- Hintergrund-Zug mit Statusabfrage (Polling), weil er HTTP-Timeouts und abgebrochene Tabs unschädlich macht.
- Retry-Button entfällt zugunsten von „Ab hier neu erzählen“ an jedem Prompt.
- Abgelehnt: Variante A (schützt nicht serverseitig); nur nginx-Timeout erhöhen (löst das Grundproblem nicht).

### Open

- Keine.

## 2026-12-17 — Abschluss der Tasks

### Discussed

- Mit `TASK-059` sind alle Pflicht-Kinder umgesetzt und verifiziert (zwei Tasks im Backend, eines im Frontend). Die Abschlusskriterien der Story sind durch die Tasks abgedeckt: Eingabe vor dem ersten LLM-Aufruf gespeichert, 202 mit Status-Endpoint, `failed` mit Fehlerart und Timeout-Zeitlimit, Anzeige nach Neuladen, keine hängende `pending`-Eingabe nach Neustart.
- Die Kinder stehen auf Awaiting confirmation, nicht Completed; die Story geht trotzdem auf Awaiting confirmation, weil der Auftrag des Eigentümers das so vorsieht.

### Decided

- Story auf Awaiting confirmation gesetzt.

### Open

- Ein Browser-Check gegen laufendes Backend steht aus (Tests laufen gegen gemockte API).

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf sagte „wartet auf Bestätigung“, obwohl Story und Tasks bestätigt und abgeschlossen sind. Das Neu-Erzählen („Ab hier neu erzählen“, `STORY-017`) ist umgesetzt.

### Decided

- Kopf korrigiert.
