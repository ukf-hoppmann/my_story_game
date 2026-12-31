# TASK-146 — Backend auf Render bereitstellen

## State

- Goal/Status: Dienst bei Render läuft, erster Deploy erfolgreich; /health noch nicht bestätigt. (2026-12-31)
- Next step: /health prüfen, dann Frontend (TASK-148) und Domain (TASK-147). (2026-12-31)
- Open: /health, Region, Auto-Deploy aus, Bewertung der Aufweckzeit, Wechsel auf prod. (2026-12-31)
- Decided:
  - Log-Modus zunächst debug, später prod (Owner, 2026-12-31)
  - Konfiguration in configs/app.online.toml, LLM-Dateien als Secret Files (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/render.md; Code Backend/configs/app.online.toml

State confirmed after entry 2026-12-31 — Erster Deploy (6b784625c3d2)

## 2026-12-31 — Plan

### Discussed

- Eigene Online-Konfiguration ohne Geheimnisse gegenüber Secret File für `app.toml`; Secrets der Modelle neben `llm.toml`.
- Die Angaben zu Secret Files und Port bei Render sind nicht gegen die Render-Doku geprüft.

### Decided

- Plan umsetzen, Log-Modus zunächst `debug` (Owner).

### Open

- Erster Deploy.

## 2026-12-31 — Erster Deploy

### Discussed

- Render meldet `Deploy succeeded | Live` für Stand 210f4a5, Dauer 52 s (Screenshot des Owners).

### Decided

- Nichts Neues.

### Open

- Antwort von `/health`.
