# TASK-146 — Backend auf Render bereitstellen

## State

- Goal/Status: Backend läuft online, ein Spielzug mit Gemini klappt. (2026-12-31)
- Next step: Aufweckzeit bewerten, Auto-Deploy prüfen. (2026-12-31)
- Open: Auto-Deploy aus, Gemini für alle Aufgaben, Bewertung der Aufweckzeit, Wechsel auf prod. (2026-12-31)
- Decided:
  - Log-Modus zunächst debug, später prod (Owner, 2026-12-31)
  - Konfiguration in configs/app.online.toml, LLM-Dateien als Secret Files (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/render.md; Code Backend/configs/app.online.toml

State confirmed after entry 2026-12-31 — Erster Spielzug (8d967f19f6ee)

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

## 2026-12-31 — Erster Spielzug

### Discussed

- Spielzug unter story.hopploh.de klappt (Angabe des Owners).

### Decided

- Nichts Neues.

### Open

- Auto-Deploy, Aufweckzeit, prod.
