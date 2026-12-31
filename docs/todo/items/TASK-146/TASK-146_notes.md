# TASK-146 — Backend auf Render bereitstellen

## State

- Goal/Status: Backend läuft bei Render, /health antwortet. (2026-12-31)
- Next step: Frontend (TASK-148) und Domain (TASK-147); danach Gemini in den Einstellungen wählen. (2026-12-31)
- Open: Region, Auto-Deploy aus, Gemini-Wahl, Bewertung der Aufweckzeit, Wechsel auf prod. (2026-12-31)
- Decided:
  - Log-Modus zunächst debug, später prod (Owner, 2026-12-31)
  - Konfiguration in configs/app.online.toml, LLM-Dateien als Secret Files (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/render.md; Code Backend/configs/app.online.toml

State confirmed after entry 2026-12-31 — Health (94df2c254839)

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

## 2026-12-31 — Health

### Discussed

- Der Dienst heißt `my_story_game`; `https://my-story-game.onrender.com/health` klappt (Angabe des Owners).

### Decided

- Nichts Neues.

### Open

- Frontend und Domain.
