# TASK-144 — Auth0 einrichten und Anmeldung prüfen

## State

- Goal/Status: Lokale Anmeldung über Auth0 klappt, Anleitung steht in den Techdocs; Abschalten der Registrierung noch nicht bestätigt. (2026-12-31)
- Next step: Owner bestätigt, dass Registrierung und google-oauth2 abgeschaltet sind. (2026-12-31)
- Open: Bestätigung zu Kriterium 3. (2026-12-31)
- Decided:
  - Nur Eingeladene melden sich an (Owner, 2026-12-31)
- References: Doku docs/techdocs/operations/auth0.md; Task TASK-143

State confirmed after entry 2026-12-31 — Lokaler Test (b045c82817e2)

## 2026-12-31 — Lokaler Test

### Discussed

- Adressen in Auth0 eingetragen. Der erste Start scheiterte: fish lud `.env.local` nicht; danach fehlte `https://` im Issuer.
- Nach der Korrektur: Anmelden, Einstellungen (Rolle `admin`) und Abmelden klappen (Angabe des Owners).

### Decided

- Nichts Neues.

### Open

- Ob Registrierung und google-oauth2 abgeschaltet sind.
