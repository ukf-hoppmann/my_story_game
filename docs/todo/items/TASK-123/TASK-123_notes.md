# TASK-123 — Verlaufsliste in den Einstellungen nur einmal bauen

## State

- Goal/Status: Vorgehen vorgelegt, wartet auf den Owner. (2026-12-26)
- Next step: Owner bestätigt das Vorgehen. (2026-12-26)
- Open:
  - Vorgehen aus dem Eintrag „Vorgehen“ (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `Frontend-Web/src/routes/Settings/`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Vorgehen (3d00d45228e5)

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
