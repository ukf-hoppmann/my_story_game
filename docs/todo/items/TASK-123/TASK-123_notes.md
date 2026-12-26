# TASK-123 — Verlaufsliste in den Einstellungen nur einmal bauen

## State

- Goal/Status: Vorgehen vom Owner bestätigt, nicht begonnen. (2026-12-26)
- Next step: Umsetzen, sobald alle Tasks der Story besprochen sind. (2026-12-26)
- Open: nichts
- Decided:
  - Eine gemeinsame Verlaufsliste, Aussehen und Texte unverändert (Owner, 2026-12-26)
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: Spec TASK-123_spec.md; `Frontend-Web/src/routes/Settings/`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Bestätigt (c4a47b4cd328)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Dreimal fast derselbe Aufbau: `PromptHistory` (`Settings.tsx:39`), `ModelHistory` (`ModelSettings.tsx:39`) und `SettingHistory` (`ImageSettings.tsx:271`).
- Unterschiede: die Abfrage, die Textzeile je Version, und die Bildeinstellungen zeigen keine Quelle der Version.
- Klein und unabhängig von den anderen Tasks.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.

## 2026-12-26 — Vorgehen

### Discussed

- Eine gemeinsame Komponente zeigt Ladezustand, Fehler und Versionen. Die drei Stellen geben nur ihre Daten und den Text je Version hinein.
- Aussehen und Texte bleiben gleich. Die Bildeinstellungen zeigen weiterhin keine Quelle der Version, weil es dort keine gibt.
- Unabhängig von den Frontend-Regeln (`TASK-121`) umsetzbar.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Genauer erklärt

### Discussed

- Der Owner wünscht eine bessere Erklärung.
- Gemeint ist der aufklappbare Verlauf in den Einstellungen: je Prompt, je Modell-Aufgabe und bei den Bildern die Liste gespeicherter Versionen mit Datum, Bearbeiter und Kennzeichen „aktiv“.
- Der Code dafür steht dreimal da. Unterschiedlich sind nur die geladene Liste, die Textzeile je Version (Prompttext, Modell mit Optionen, Bildmodell mit Anzahl LoRAs) und das Kennzeichen der Herkunft, das bei den Bildern fehlt.
- Folge heute: Eine Änderung an der Liste, etwa ein Knopf „Wiederherstellen“, müsste dreimal gebaut werden.

### Decided

- Noch nichts.

### Open

- Siehe Kopf.

## 2026-12-26 — Bestätigt

### Discussed

- Vorgehen genauer erklärt.

### Decided

- Bestätigt (Owner, 2026-12-26).

### Open

- Nichts.
