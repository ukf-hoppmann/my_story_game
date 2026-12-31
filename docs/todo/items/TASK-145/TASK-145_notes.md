# TASK-145 — Online-Datenbank bei Neon einrichten

## State

- Goal/Status: Backend läuft auf Render gegen Neon; Postgres-Version noch nicht bestätigt. (2026-12-31)
- Next step: Postgres-Version bestätigen, dann Abschluss. (2026-12-31)
- Open: Postgres-Version. (2026-12-31)
- Decided:
  - Neon im Gratis-Tarif, Region Frankfurt (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/neon.md; Story STORY-028

State confirmed after entry 2026-12-31 — Lauf auf Render (5c47c0c496e9)

## 2026-12-31 — Projekt angelegt

### Discussed

- Projekt `my-story-game`, AWS Frankfurt, Free Plan (Screenshot des Owners).
- Probelauf der Migrationen mit dem lokalen Image erklärt.

### Decided

- Neon eintragen, weiter mit Render (Owner).

### Open

- Ergebnis des Probelaufs.

## 2026-12-31 — Probelauf

### Discussed

- Migrationslauf mit dem lokalen Image gegen Neon: Ausgabe `Fertig` (Screenshot des Owners).

### Decided

- Nichts Neues.

### Open

- Lauf des Backends auf Render.

## 2026-12-31 — Lauf auf Render

### Discussed

- Backend auf Render antwortet auf /health mit der Neon-Adresse als Datenbank.

### Decided

- Nichts Neues.

### Open

- Postgres-Version.
