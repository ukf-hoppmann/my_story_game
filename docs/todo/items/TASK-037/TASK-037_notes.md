# TASK-037 — Strikte JSON-Schema-Ausgabe der Erzähl-Calls live gegen Gemini und Groq verifizieren

## State

- Goal/Status: Für Gemini belegt (11 von 11 Erzähl-Aufrufen schemakonform), für Groq nur eine Eröffnung und noch kein Zug. (2026-12-31)
- Next step: Mit Groq einige Züge spielen; dafür reicht das heutige Token-Limit je Minute vermutlich nicht. (2026-12-31)
- Open:
  - Groq: `story_generation` noch ohne echten Aufruf (2026-12-31)
  - Kriterium 3: der übersprungene Live-Test fehlt (2026-12-31)
- Decided: Nichts. (2026-12-31)
- References: TASK-033, TASK-104, TASK-138

State confirmed after entry 2026-12-31 — Belege aus dem Testspiel (56aabcb2ea0c)

## 2026-12-31 — Belege aus dem Testspiel

### Discussed

Grundlage: Logs aus dem Export vom 2026-12-31. Alle Aufrufe gingen mit striktem Schema hinaus.

| Anbieter | Eröffnung | Züge | Vorschläge zum Weiterspielen |
|---|---|---|---|
| Gemini, `gemini-3.5-flash-lite` | 1 von 1 gültig | 10 von 10 gültig | immer 3 oder 4 |
| Groq, `gpt-oss-120b` | 1 von 1 gültig | kein Aufruf | 4 |

- Abweichungen vom Schema gab es bei keinem Anbieter. Eine Sonderbehandlung ist nach diesen Daten nicht nötig.
- Gescheitert sind nur Aufrufe der Extraktion, und zwar am Anbieter selbst: Groq am Token-Limit, Gemini vereinzelt mit 503 (Überlastung, zweiter Versuch gelang).

### Decided

- Nichts.

### Open

- Siehe Kopf.
