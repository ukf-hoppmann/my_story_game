# NEW-audit-verlaufsliste — Verlaufsliste in den Einstellungen nur einmal bauen

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Plan vorlegen und Freigabe einholen. (2026-12-26)
- Open: nichts
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `Frontend-Web/src/routes/Settings/`, `docs/development/interfaces/catalog-frontend.md`

State confirmed after entry 2026-12-26 — Befund aus dem Audit (bc11819801a4)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Dreimal fast derselbe Aufbau: `PromptHistory` (`Settings.tsx:39`), `ModelHistory` (`ModelSettings.tsx:39`) und `SettingHistory` (`ImageSettings.tsx:271`).
- Unterschiede: die Abfrage, die Textzeile je Version, und die Bildeinstellungen zeigen keine Quelle der Version.
- Klein und unabhängig von den anderen Tasks.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Nichts.
