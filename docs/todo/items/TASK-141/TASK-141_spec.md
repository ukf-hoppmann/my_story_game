# TASK-141 — Spec

## Was und warum

Vorher meldete sich das Frontend mit `keycloak-js` direkt bei Keycloak an, hielt
das Token im Browser und schickte es bei jeder Anfrage mit. Ein ausgestelltes
Token galt bis zum Ablauf (1 Stunde), auch nach dem Abmelden.

Jetzt meldet das Backend den Nutzer an und speichert die Sitzung. Der Browser
bekommt nur ein Cookie mit einer zufälligen Kennung. Das Backend spricht mit dem
Anbieter über OpenID Connect (OIDC); dessen Besonderheiten stehen in einem
kleinen Profil.

Nicht enthalten: ein zweiter Anbieter, das Hosting und die Übernahme von
Spielständen auf neue Identitäten.

## Ablauf

```text
Anmelden   Browser → GET /api/v1/auth/login → Keycloak (Passwort)
           → GET /api/v1/auth/callback → Backend tauscht den Code gegen das
           ID-Token, prüft es, legt die Sitzung an, setzt das Cookie
           → zurück zur vorherigen Seite des Frontends
Anfrage    Cookie → Backend schlägt die Sitzung nach → RunInitiator, Rollen
Abmelden   POST /api/v1/auth/logout → Sitzung gelöscht → Browser geht zur
           Abmeldeseite des Anbieters → Startseite
```

## Endpunkte

| Aufruf | Ergebnis |
|---|---|
| `GET /api/v1/auth/login?return_to=/pfad` | 302 zum Anbieter; `return_to` nur als Pfad im Frontend, sonst `/` |
| `GET /api/v1/auth/callback` | Cookie und 303 zum Frontend; bei Fehler 303 zur Startseite mit `?login_error=1`, ohne Einzelheiten |
| `POST /api/v1/auth/logout` | `{"logout_url": string}`, Cookie gelöscht; auch ohne Sitzung erfolgreich |
| `GET /api/v1/session` | immer 200: `{"authenticated", "username", "is_admin"}` |

Alle anderen geschützten Endpunkte antworten ohne gültige Sitzung wie bisher mit
401. Den Zugang mit `Authorization: Bearer` gibt es nicht mehr. Die Anleitung
für `curl` in `operations/keycloak.md` wird auf das Cookie umgestellt.

## Aufbau Backend

```text
application/authentication/            StartLogin, CompleteLogin,
                                       ResolveSession, EndSession (Leafs)
                                       Ports: IdentityProvider,
                                       LoginAttemptStore, SessionStore
infrastructure/auth/                   OidcIdentityProvider, Profil KEYCLOAK
infrastructure/persistence/postgres/   Speicher für Versuche und Sitzungen
api/routers/authentication.py          Cookies, Weiterleitungen, Antworten
api/dependencies.py                    Cookie → ResolveSession → Aufrufer
api/app.py                             Composition Root: wählt und verdrahtet
```

- Jede Operation folgt dem Operation Contract mit typisierten Fehlern.
- `get_current_initiator`, `get_verified_caller` und `require_admin` behalten
  Namen und Bedeutung; die übrigen Router ändern sich nicht.
- `VerifiedCaller` zieht in die Anwendungsschicht. `api/auth/` entfällt.
- Das Profil beschreibt: Pfade für Anmeldung, Token, Schlüssel und Abmeldung,
  dazu Rollen und Anzeigename aus den Claims. Signatur, Issuer, Client,
  Ablauf, `nonce` und `sub` prüft immer der gemeinsame Teil.
- `httpx` und `pyjwt` sind schon vorhanden; keine neue Abhängigkeit.

## Gespeicherte Daten

- `login_attempts`: `state`, `nonce`, PKCE-Schlüssel, Rückkehrpfad; gültig 10
  Minuten, nur einmal verwendbar und über ein kurzes Cookie an den Browser
  gebunden, der die Anmeldung begonnen hat.
- `login_sessions`: SHA-256 der Kennung (nie die Kennung selbst), Issuer,
  Subject, Anzeigename, Rollen, ID-Token für die Abmeldung beim Anbieter,
  Zeitpunkte für Beginn, letzte Nutzung und Ende.
- Access- und Refresh-Token werden verworfen. Das Backend braucht sie nicht:
  Es fragt beim Anbieter nach der Anmeldung nichts mehr ab.
- Abgelaufene Zeilen werden bei jeder neuen Anmeldung entfernt.
- Dauer: Ende nach 12 Stunden ohne Nutzung, spätestens nach 7
  Tagen. Beides ist einstellbar.

## Sicherheit

- Sitzungs-Cookie: `HttpOnly`, `SameSite=Lax`, `Path=/`, ohne `Domain`.
  `Secure`, sobald die öffentliche Adresse des Backends `https` ist.
- Schreibende Anfragen brauchen einen `Origin` aus
  `STORY_GAME_CORS_ALLOWED_ORIGINS`, sonst 403. Zusammen mit `SameSite` ersetzt
  das ein eigenes CSRF-Token.
- Jede Anmeldung erzeugt eine neue Kennung.
- Cookie, Kennung, Code und Tokens stehen nie im Log. Die Rückkehradresse
  protokolliert das Backend ohne Parameter; nginx lässt sie und die
  Abmeldeadresse von Keycloak im Zugriffslog weg.
- Eine gescheiterte Anmeldung steht mit Grund als `login_failed` im Log.
- Der Browser erreicht Frontend und Backend unter derselben Adresse; nginx leitet
  `/api/` weiter. Unter `.localhost` kann WebKit (Safari, DuckDuckGo) Subdomains
  für fremde Seiten halten und das Cookie zurückhalten.
- Nach einer geglückten Anmeldung hängt das Backend `signed_in=1` an die Adresse.
  Findet das Frontend dann keine Sitzung, zeigt es die Startseite mit einem
  Hinweis und startet keine weitere Anmeldung.

## Konfiguration

| Variable | Bedeutung, Vorgabe |
|---|---|
| `STORY_GAME_AUTH_PROVIDER` | `keycloak`; ein unbekannter Wert bricht den Start ab |
| `STORY_GAME_AUTH_ISSUER` | ersetzt `STORY_GAME_KEYCLOAK_ISSUER`, gleicher Wert |
| `STORY_GAME_AUTH_INTERNAL_URL` | Adresse für Aufrufe des Backends an den Anbieter; ersetzt `STORY_GAME_KEYCLOAK_JWKS_URI` |
| `STORY_GAME_AUTH_CLIENT_ID` | `story-game-backend`; ersetzt `STORY_GAME_KEYCLOAK_AUDIENCE` |
| `STORY_GAME_AUTH_CLIENT_SECRET` | Pflicht, nie im Log |
| `STORY_GAME_PUBLIC_URL` | öffentliche Adresse des Backends, für die Rückkehradresse |
| `STORY_GAME_FRONTEND_URL` | Ziel nach An- und Abmelden |
| `STORY_GAME_SESSION_IDLE_MINUTES`, `STORY_GAME_SESSION_MAX_HOURS` | Dauer der Sitzung |

Ist eine alte Variable `STORY_GAME_KEYCLOAK_*` noch gesetzt, bricht der Start ab
und nennt den neuen Namen. `VITE_KEYCLOAK_*` entfällt.

## Keycloak

- Neuer vertraulicher Client `story-game-backend` mit Secret, PKCE, Rückkehr-
  und Abmeldeadresse. Ein Mapper schreibt die Realm-Rollen ins ID-Token.
  `story-game-frontend` entfällt in der Realm-Datei.
- Ein bestehendes Realm wird nicht neu importiert. Die Doku beschreibt, wie der
  Client dort von Hand angelegt wird. `reset-auth` ist nur für reine
  Testumgebungen geeignet: Selbst angelegte Nutzer bekämen eine neue Identität
  und verlören ihre Spiele.
- Der Issuer bleibt zeichengenau gleich; `sub` hängt am Nutzer, nicht am
  Client. Deshalb bleiben die Spiele zugeordnet.

## Frontend

- `keycloak-js`, `silent-check-sso.html` und `setAuthHeaderProvider` entfallen.
  Alle Anfragen senden das Cookie mit (`credentials: "include"`).
- `GET /api/v1/session` läuft über `apiSlice`. `useSession` ist die einzige
  Quelle für Anmeldung, Namen und Admin-Recht; `isAdmin` und `currentUsername`
  entfallen.
- Abgemeldet: Die Kopfzeile zeigt wie bisher „Anmelden“; der Knopf öffnet
  `/api/v1/auth/login` mit der aktuellen Seite. Wer eine geschützte Seite ohne
  Sitzung öffnet, kommt direkt zur Anmeldung und danach auf diese Seite. Endet die
  Sitzung, während eine Seite offen ist, erscheint die Startseite.
- Antwortet das Backend mit 401 oder bekommt das Fenster den Fokus, wird die
  Sitzung neu abgefragt. So merkt auch ein zweiter Tab, dass er abgemeldet ist.
- Ist das Backend nicht erreichbar, erscheint ein Fehler, nicht „abgemeldet“.

## Regeländerungen (freigegeben am 2026-12-30)

1. `architecture.md` Regel 10, neuer Punkt: "Login sessions and login attempts
   are not removable application data in this sense. They are deleted directly
   on logout or expiry; there is no archive." Ohne die Ausnahme müssten
   abgemeldete Sitzungen erst archiviert werden.
2. Scope `persistence`, neue Zeile unter Responsibilities: "Login sessions |
   Postgres session store behind an application port | Look a session up, end
   it | Store the plain session id or provider access tokens".

Die neuen Dateien außerhalb der Persistenz kommen in `test_scopes.py` in die
Liste ohne Scope.

## Risiken

- Das Backend holt das Token intern über `http://keycloak:8080`, der Browser
  nutzt `auth.storygame.localhost`. Der Issuer im ID-Token ist trotzdem die
  Browser-Adresse; mit Keycloak 26.0.8 geprüft. `KC_HOSTNAME` ist nicht nötig.
- Wird einem Nutzer die Admin-Rolle entzogen oder sein Konto gesperrt, wirkt das
  erst bei der nächsten Anmeldung, spätestens am Ende der Sitzung.
- Ein Abmelden direkt bei Keycloak beendet die Sitzung im Spiel nicht.
- Backend und Frontend müssen gemeinsam ausgeliefert werden.

## Tests

- Operationen einzeln mit Testdoubles: abgelaufener, fremder und doppelt
  benutzter Versuch, abgelaufene Sitzung, Abmelden.
- `OidcIdentityProvider` gegen eigene Schlüssel: die Fälle aus
  `test_token_verifier.py`, dazu `nonce`, Fehler des Anbieters und das
  erfundene zweite Profil.
- API: ganzer Ablauf mit falschem Anbieter, Cookie-Eigenschaften, `Origin`,
  `return_to` nach außen, zwei Clients mit derselben Sitzung beim Abmelden.
- Die Testdateien in `Backend/tests/api`, die heute selbst Tokens bauen, nutzen
  einen gemeinsamen Helfer für Sitzungen.
- Frontend: abgemeldet, angemeldet, Admin, 401 im laufenden Betrieb, Backend
  nicht erreichbar.

## Betroffene Dateien

- Backend: siehe Aufbau; dazu `api/config.py`, neue SQL-Migration, Schemas
- Frontend: `src/api/auth.ts`, `client.ts`, `apiSlice.ts`, `queryError.ts`,
  `src/app/RequireAuth.tsx`, `RequireAdmin.tsx`, `useSession.ts`, `AppShell`,
  `ErrorBanner`, `Library`, Übersetzungen, `package.json`
- Betrieb: `compose.yaml`, `Backend/.env.example`, Realm-Datei,
  `configs/nginx/storygame.conf`
- Docs: `http-api.md`, `persistence.md`, alle drei Kataloge, Techdocs samt
  `operations/keycloak.md`, beide READMEs
