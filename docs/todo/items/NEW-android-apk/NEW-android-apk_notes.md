# NEW-android-apk — Android-App als APK

## State

- Goal/Status: Statt der Hülle eine App mit eigener Oberfläche für Handy und Tablet; Planung läuft (2027-01-01).
- Next step: Oberfläche besprechen, dann Umsetzung freigeben lassen.
- Open:
  - Aufbau der Oberfläche auf Handy und Tablet (2027-01-01)
  - Ziel und Kriterien der Story an die eigene Oberfläche anpassen (2027-01-01)
  - `STORY-029` und `STORY-030` zurückstellen (2027-01-01)
- Decided:
  - Nur Android, kein iPhone (2027-01-01)
  - Eigene Oberfläche in der APK, das Backend bleibt (2027-01-01)
  - Anmeldung über das Backend mit Rücksprung in die App (2027-01-01)
- References: apk/PLAN.md, `EPIC-006`

State confirmed after entry 2027-01-01 — Eigene Oberfläche und Anmeldung (b3e4c3124676)

## 2027-01-01 — Eigene Oberfläche und Anmeldung

### Discussed

- Umfang: Hülle um die Website, App mit eigener Oberfläche am vorhandenen
  Backend oder App ganz ohne Server. Ohne Server müsste das Backend neu
  geschrieben werden, und jeder bräuchte einen eigenen Gemini-Schlüssel.
- Anmeldung über das Backend: Auth0 bleibt unverändert; neu sind Rücksprung,
  Einmal-Code und Sitzung ohne Cookie. App direkt mit Auth0: neue Anwendung bei
  Auth0, Tokenprüfung und Rollen zusätzlich im Backend, Erneuern in der App.
  Empfehlung: über das Backend.
- Anmeldeseite fest in der App: vom Standard RFC 8252 abgeraten.

### Decided

- Nur Android (Owner).
- App mit eigener, auf Handy und Tablet zugeschnittener Oberfläche; das Backend
  bleibt (Owner). Ersetzt die Hülle.
- Anmeldung über das Backend (Owner).

### Open

- Oberfläche; Anpassung der Story; Umgang mit `STORY-029` und `STORY-030`.
