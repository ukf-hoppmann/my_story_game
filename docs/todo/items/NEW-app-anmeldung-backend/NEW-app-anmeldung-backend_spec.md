# NEW-app-anmeldung-backend — Anmeldung der App im Backend (Spec)

## Ablauf

1. Die App erzeugt ein Geheimnis `verifier` und öffnet im Browserfenster
   `GET /api/v1/auth/login?app_challenge=<BASE64URL(SHA-256(verifier))>`
   (ohne `=`, genau 43 Zeichen; anderes Format: 422).
2. Das Backend meldet wie bisher beim Anbieter an, aber mit `prompt=login`: Es
   fragt immer nach den Zugangsdaten.
3. `GET /api/v1/auth/callback` erkennt am gespeicherten Anmeldeversuch die App.
   Es legt **keine** Sitzung und kein Sitzungs-Cookie an, sondern eine Übergabe,
   und antwortet mit 303 auf
   `io.github.ukf-hoppmann.storygame://login?code=<Einmal-Code>`.
4. `POST /api/v1/auth/app/session` mit `{"code", "verifier"}` tauscht die
   Übergabe gegen eine Sitzung: 200 `{"session_token"}`, `Cache-Control: no-store`.
5. Die App schickt `Authorization: Bearer <session_token>`.

Die Adresse in Schritt 3 hat einen Bindestrich statt des Unterstrichs der
App-Kennung, weil ein Unterstrich in einem URL-Schema nicht erlaubt ist. Sie ist
eine Konstante im Backend.

## Regeln

- **Übergabe:** neue Tabelle `login_handovers`; gespeichert wird der Hash des
  Codes (wie bei Sitzungen), dazu `app_challenge`, Identität, Anzeigename,
  `logout_hint` und Ablauf. Gültig 2 Minuten. Lesen und Löschen in einem
  Schritt: Auch ein Versuch mit falschem `verifier` verbraucht den Code.
  Vergleich mit `hmac.compare_digest`. Abgelaufene Übergaben werden beim
  Anlegen einer neuen entfernt.
- **Fehler beim Tausch** (unbekannt, abgelaufen, falsches Geheimnis): immer
  dieselbe Antwort 401 `unauthorized`, ohne Grund; der Grund steht im Log wie bei
  `LoginFailed`, ohne Code und Geheimnis.
- **Fehler bei der Anmeldung** einer App: Rücksprung auf
  `io.github.ukf-hoppmann.storygame://login?error=1` statt auf die Website. Damit
  das auch ohne gültigen Anmeldeversuch geht, merkt sich `login` die App in einem
  eigenen Cookie neben `story_game_login` (gleiche Eigenschaften und Dauer).
- **Sitzungsart:** `LoginSession` trägt die Art `browser` oder `app`. Eine Sitzung
  der App endet 90 Tage nach der letzten Nutzung und hat kein festes Höchstalter
  (`expires_at` leer). Neue Einstellung `STORY_GAME_APP_SESSION_IDLE_DAYS`,
  Standard 90. Werte der Website bleiben.
- **Aufräumen:** `remove_expired_sessions` bekommt die Frist je Art. Eine
  Anmeldung auf der Website darf keine App-Sitzung löschen, die länger als zwölf
  Stunden ruht (eigener Test).
- **Rollen:** Eine App-Sitzung trägt keine Rollen. Admin-Endpunkte antworten ihr
  mit 403, `GET /api/v1/session` mit `is_admin: false`.
- **Woran die Sitzung erkannt wird:** Steht eine Kopfzeile `Authorization` in der
  Anfrage, zählt nur sie, nie zusätzlich das Cookie. Die Kopfzeile nimmt nur
  App-Sitzungen an, das Cookie nur Browser-Sitzungen. `require_own_origin` gilt
  nur für das Cookie, weil ein Browser die Kopfzeile nicht von selbst mitschickt.
  Das gilt für alle Endpunkte mit Anmeldung, auch `GET /api/v1/session` und
  `POST /api/v1/auth/logout`.
- **Abmelden** der App beendet ihre Sitzung im Backend. Die `logout_url` in der
  Antwort nutzt die App nicht; `prompt=login` verhindert ein stilles Anmelden.
- **CORS:** Die Herkunft der App `https://localhost` ist fest erlaubt, aber nicht
  Teil von `cors_allowed_origins`: schreibende Anfragen mit Cookie lehnt das
  Backend von dort weiter ab.

## Betroffen

`application/authentication/` (neue Operation `RedeemLoginHandover`, eigener Port
`LoginHandoverStore`), `infrastructure/auth/oidc_provider.py`,
`infrastructure/persistence/postgres/authentication_store.py` und eine neue
Migration mit der nächsten freien Nummer, `api/routers/authentication.py`,
`api/dependencies.py`, `api/app.py`, `api/config.py`, Test-Doubles.
Dokumente: `http-api.md`, `persistence.md`, Kataloge, Techdocs `interfaces.md`,
`configuration.md`, `architecture.md`.

Die Migration verändert bestehende Sitzungen nicht: Sie werden `browser`.

## Tests

Test zuerst. Bestehende Testfälle der Website-Anmeldung bleiben inhaltlich
unverändert. Neu mindestens: ganzer Ablauf; jeder Fehlerfall oben; Code zweimal;
Cookie-Sitzung in der Kopfzeile und App-Sitzung im Cookie werden abgelehnt;
Schreiben mit Kopfzeile ohne `Origin`; 89 und 90 Tage ohne Nutzung; Zugriffs-Log
und Fehler-Log ohne Code, Geheimnis und Token.

## Nicht Teil

Frontend, App, Auth0-Einstellungen, Verwaltung angemeldeter Geräte.
