# TASK-143 — Anbieterprofil für Auth0 im Backend

## State

- Goal/Status: Erledigt, vom Owner bestätigt. (2026-12-31)
- Next step: Merge nach main erst auf Verlangen. (2026-12-31)
- Open: Verhalten gegen das echte Auth0 ungeprüft, folgt in TASK-144. (2026-12-31)
- Decided:
  - Anmeldung online über Auth0, siehe STORY-028 (Owner, 2026-12-31)
  - Plan freigegeben, Rollen-Claim `https://story-game/roles`; Umsetzung in neuer Session (Owner, 2026-12-31)
- References: Code Backend/src/story_game/infrastructure/auth/profiles.py, Backend/tests/infrastructure/auth/test_oidc_provider.py, compose.yaml

State confirmed after entry 2026-12-31 — Abschluss (cd0191fc71d0)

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

## 2026-12-31 — Freigabe

### Discussed

- Plan in drei Abschnitten: Profil mit Tests, `compose.yaml` überschreibbar, Doku und Abschluss.

### Decided

- Umsetzen in einer neuen Session mit Sonnet (Owner).

### Open

- Keine.

## 2026-12-31 — Umsetzung

### Discussed

- Profil `auth0` mit Tests, Anmeldewerte in `compose.yaml` überschreibbar, Doku ergänzt.
- Geprüft: alle Backend-Tests mit lokaler PostgreSQL (3667 bestanden, 10 Live-Tests für LM Studio übersprungen); aufgelöste Compose-Konfiguration ohne Angaben unverändert.
- Nicht geprüft: Anmelden und Abmelden gegen das echte Auth0 (TASK-144).

### Decided

- Nichts Neues.

### Open

- Keine.

## 2026-12-31 — Abschluss

### Discussed

- Ergebnis berichtet, Bestätigung erfragt.

### Decided

- TASK-143 ist erledigt (Owner).

### Open

- Keine.
