# TASK-059 — Hintergrund-Zug im Frontend anzeigen

## State

- Goal/Status: Abgeschlossen, vom Owner am 2026-12-17 bestätigt. (2026-12-25)
- Next step: Keiner. (2026-12-25)
- Open:
  - Browser-Check von Fehler, Timeout und Neuladen steht aus (`STORY-016`) (2026-12-25)
- Decided:
  - `submitTurn` und `playerInput` (Query mit `pollingInterval` 2000) ersetzen `playTurn` samt Polling-Schleife (2026-12-17)
  - Abgefragt wird die zuletzt abgeschickte Eingabe oder nach Neuladen eine `pending` `open_input`; `failed` wird ohne Abfrage angezeigt (2026-12-17)
  - Ein Prompt gilt als laufend, bis der neu geladene Run seinen Zug enthält (2026-12-17)
  - Der Slot `actions` von `PromptEntry` trägt den Icon-Button „Ab hier neu erzählen“ (`TASK-062`) (2026-12-25)
  - Abgelehnte Absendung (z. B. 409) gibt den Text ins Eingabefeld zurück; Code `turn_in_progress` (2026-12-17)
  - Fortsetzungsvorschläge kommen aus dem geladenen Run, nicht mehr aus dem Zugergebnis (`TASK-073`) (2026-12-25)
  - Nur deutsche Texte, da keine englische Übersetzung gebündelt wird (2026-12-17)
- References: Spec STORY-016_spec.md; `TASK-058`; `TASK-062`; `TASK-073`; `STORY-017`

State confirmed after entry 2026-12-25 — Notizen an den Ist-Stand angepasst (e82c655d0d23)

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

## 2026-12-25 — Notizen an den Ist-Stand angepasst

### Discussed

- Der Kopf wartete noch auf Bestätigung und nannte `STORY-017` als nächsten Schritt; sie ist abgeschlossen.
- Seitdem geändert: Vorschläge überstehen das Neuladen (6611ebc) und lassen sich wegklappen (2ba40c2); der Button nach einem fehlgeschlagenen Prompt erscheint ohne Neuladen (6406d40).
- Abgeglichen mit dem Code von Backend 0.6.10 und Frontend 0.6.4. An diesem Stand: Backend 2084 Tests mit PostgreSQL bestanden, 10 übersprungen (Live-LM-Studio); Frontend 345 Tests bestanden, `tsc -b` ohne Fehler. Kein echtes Modell, kein echtes Modal, kein Browser-Lauf.

### Decided

- Kopf an Archiv und Code angeglichen; frühere Einträge bleiben unverändert.
