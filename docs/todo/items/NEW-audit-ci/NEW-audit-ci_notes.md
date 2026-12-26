# NEW-audit-ci — Automatische Prüfung bei jedem Push einrichten

## State

- Goal/Status: Befund dokumentiert, nicht begonnen. (2026-12-26)
- Next step: Owner entscheidet, ob eine automatische Prüfung gewünscht ist. (2026-12-26)
- Open:
  - Gewünscht? Kostet je nach Tarif Rechenminuten auf GitHub (2026-12-26)
- Decided:
  - Task aus dem Audit anlegen (Owner, 2026-12-26)
- References: `README.md`, `docs/techdocs/operations.md`; `NEW-audit-typpruefung` (kommt später dazu)

State confirmed after entry 2026-12-26 — Befund aus dem Audit (781ab97a6a23)

## 2026-12-26 — Befund aus dem Audit

### Discussed

- Im Repository gibt es keine Konfiguration für automatische Prüfungen (kein `.github`). Architektur-, Persistenz- und Frontend-Tests greifen nur, wenn sie jemand startet.
- Ohne `STORY_GAME_POSTGRES_DSN` werden 122 Tests übersprungen und der Lauf ist trotzdem grün. 112 davon brauchen nur eine Datenbank; die übrigen 10 sind Live-Tests gegen LM Studio.
- Dauer im Audit: Backend mit PostgreSQL rund 30 Sekunden, Frontend rund 20 Sekunden (ohne Installation).
- Die Typprüfung des Backends kommt dazu, sobald `NEW-audit-typpruefung` fertig ist; dieser Task wartet nicht darauf.

### Decided

- Task aus dem Audit anlegen (Owner, 2026-12-26).

### Open

- Siehe Kopf.
