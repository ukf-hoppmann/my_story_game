# TASK-143 — Anbieterprofil für Auth0 im Backend

## State

- Goal/Status: Plan vorgelegt, Freigabe offen; kein Code geändert. (2026-12-31)
- Next step: Nach Freigabe umsetzen, Test zuerst. (2026-12-31)
- Open: Freigabe des Plans, Name des Rollen-Claims. (2026-12-31)
- Decided:
  - Anmeldung online über Auth0, siehe STORY-028 (Owner, 2026-12-31)
- References: Code Backend/src/story_game/infrastructure/auth/profiles.py, Backend/tests/infrastructure/auth/test_oidc_provider.py, compose.yaml

State confirmed after entry 2026-12-31 — Entwurf (82283d8c992d)

## 2026-12-31 — Entwurf

### Discussed

- Der gemeinsame OIDC-Adapter kann unverändert bleiben; Auth0 braucht nur ein Profil (`/authorize`, `/oauth/token`, `/.well-known/jwks.json`, `/oidc/logout`).
- Der Issuer von Auth0 endet mit `/`; `STORY_GAME_AUTH_ISSUER` muss ihn genau so enthalten.
- Rollen kommen über eine Action als Claim mit Namensraum ins ID-Token; Benutzername aus `nickname`.
- `compose.yaml` legt die Anmeldewerte fest; für den lokalen Test mit Auth0 müssen sie überschreibbar werden.

### Decided

- Noch nichts.

### Open

- Rollen-Claim `https://story-game/roles` (Vorschlag).
