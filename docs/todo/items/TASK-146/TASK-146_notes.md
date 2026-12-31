# TASK-146 — Backend auf Render bereitstellen

## State

- Goal/Status: Online-Konfiguration und Anleitung im Repository; Dienst bei Render noch nicht angelegt. (2026-12-31)
- Next step: Owner legt den Web Service nach der Anleitung an. (2026-12-31)
- Open: Erster Deploy, Regionen, Bewertung der Aufweckzeit, Wechsel auf prod. (2026-12-31)
- Decided:
  - Log-Modus zunächst debug, später prod (Owner, 2026-12-31)
  - Konfiguration in configs/app.online.toml, LLM-Dateien als Secret Files (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/render.md; Code Backend/configs/app.online.toml

State confirmed after entry 2026-12-31 — Plan (8be625bbe03a)

## 2026-12-31 — Plan

### Discussed

- Eigene Online-Konfiguration ohne Geheimnisse gegenüber Secret File für `app.toml`; Secrets der Modelle neben `llm.toml`.
- Die Angaben zu Secret Files und Port bei Render sind nicht gegen die Render-Doku geprüft.

### Decided

- Plan umsetzen, Log-Modus zunächst `debug` (Owner).

### Open

- Erster Deploy.
