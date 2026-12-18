# TASK-059 — Hintergrund-Zug im Frontend anzeigen

## State

- Goal/Status: Umgesetzt, verifiziert (Frontend-Tests und `tsc -b` grün, kein Browser-Check) und bestätigt; abgeschlossen. (2026-12-18)
- Next step: Keiner (der Slot `actions` wird von `TASK-062` genutzt).
- Open:
  - Keine (2026-12-17)
- Decided:
  - `playTurn` samt Polling-Schleife ist aus `client.ts` entfernt; `submitTurn` und `playerInput` (Query mit `pollingInterval` 2000) ersetzen es (2026-12-17)
  - Abgefragt wird die zuletzt abgeschickte Eingabe oder nach Neuladen eine `pending` `open_input`; `failed` wird ohne Abfrage angezeigt (2026-12-17)
  - Ein Prompt gilt als laufend, bis der neu geladene Run seinen Zug enthält (2026-12-17)
  - `PromptEntry` mit Slot `actions` für spätere Buttons (2026-12-17)
  - Abgelehnte Absendung (z. B. 409) gibt den Text ins Eingabefeld zurück; Code `turn_in_progress` (2026-12-17)
  - Nur deutsche Texte, da keine englische Übersetzung gebündelt wird (2026-12-17)
- References: Spec STORY-016_spec.md; `TASK-058`; `STORY-017`

State confirmed after entry 2026-12-18 — Notizen an den Ist-Stand angepasst (169908a13964)

## 2026-12-17 — Umsetzung

### Discussed

- Wie die Abfrage aus der Komponente gesteuert wird: `pollingInterval` kann nicht vom eigenen Ergebnis abhängen; gewählt wurde ein kleiner State `settledId`, der das Polling beendet, sobald die Eingabe `done` oder `failed` ist. Alternative (Polling-Schleife im Client lassen) widerspricht dem Auftrag.
- Auf `done` warten, bis der Zug im Run steht, damit zwischen Ergebnis und Neuladen weder Lücke noch Doppelanzeige entsteht.
- „Texte über i18n (de/en)“: es gibt nur `i18n/de`; eine englische Datei wäre neue Infrastruktur und wurde nicht angelegt.

### Decided

- Abgelehnt: eigener Retry-Button (Wiederholen läuft später über „Ab hier neu erzählen“).
- `playTurn` samt Polling-Schleife und `setTurnPollInterval` ist aus `client.ts` entfernt; `submitTurn` (Mutation) und `playerInput` (Query mit `pollingInterval` 2000) ersetzen es.
- Abgefragt wird die zuletzt abgeschickte Eingabe oder nach Neuladen eine `pending` `open_input`; eine `failed` `open_input` wird ohne Abfrage angezeigt.
- Ein Prompt gilt als laufend, bis der neu geladene Run seinen Zug (`input_id`) enthält; bei `done` wird der Run einmal neu geladen und die Fortsetzungsoptionen übernommen.
- Prompt-Eintrag ist die Komponente `PromptEntry` (Varianten `text`, `chat`) mit Slot `actions` für spätere Buttons.
- Eine abgelehnte Absendung (z. B. 409) gibt den Text ins Eingabefeld zurück; neuer bekannter Code `turn_in_progress`.
- Nur deutsche Texte, weil das Projekt keine englische Übersetzung bündelt.

## 2026-12-18 — Notizen an den Ist-Stand angepasst

### Discussed

- Kopf sagte „wartet auf Bestätigung“; der Task ist bestätigt und abgeschlossen.

### Decided

- Status und nächster Schritt im Kopf korrigiert.
