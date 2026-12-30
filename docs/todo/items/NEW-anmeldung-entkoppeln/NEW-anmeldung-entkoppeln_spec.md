# NEW-anmeldung-entkoppeln — Spec

## Was und warum

Der Spielkern kennt nur `RunInitiator(issuer, subject)`. An Keycloak gebunden
sind die Ränder: der Token-Prüfer und die Einstellungen im Backend und
`keycloak-js` im Frontend. Künftig sprechen beide nur OpenID Connect (OIDC).
Die Besonderheiten eines Anbieters stehen in einem kleinen Profil.

Nicht enthalten: ein zweiter Anbieter, das Hosting und die Übernahme von
Spielständen auf neue Identitäten.

## Aufbau Backend

```text
application/authentication.py          Port TokenVerifier, VerifiedCaller,
                                       TokenVerificationError
infrastructure/auth/oidc_verifier.py   OidcTokenVerifier (gemeinsam)
infrastructure/auth/profiles.py        OidcProviderProfile, KEYCLOAK, Auswahl
api/dependencies.py                    nutzt nur den Port
api/app.py                             Composition Root: wählt und verdrahtet
```

- Der Port gehört in die Anwendungsschicht, weil Infrastruktur nicht aus `api`
  importieren darf (Regel 3).
- `TokenVerifier.verify_caller(token) -> VerifiedCaller` ist die einzige
  Methode. `verify` entfällt; nur Tests nutzen sie. Ein ungültiges Token löst
  weiter `TokenVerificationError` aus und wird in `dependencies.py` zu 401.
- `OidcProviderProfile` ist unveränderlich und beschreibt: Anbieter-ID,
  Schlüssel-URL aus dem Issuer, Rollen aus den Claims, Anzeigename aus den
  Claims. `KEYCLOAK` übernimmt die heutigen Regeln:
  `<issuer>/protocol/openid-connect/certs`, `realm_access.roles`,
  `preferred_username`.
- Signatur (RS256), Issuer, Ablauf, Audience und `sub` prüft der gemeinsame
  Prüfer, nie das Profil.
- `VerifiedCaller.roles` enthält die Rollennamen der Anwendung. `ADMIN_ROLE`
  und `require_admin` bleiben unverändert.
- `get_verified_caller` prüft nicht mehr auf eine konkrete Klasse.

## Konfiguration

| Neu | Bisher | Vorgabe |
|---|---|---|
| `STORY_GAME_AUTH_PROVIDER` | – | `keycloak` |
| `STORY_GAME_AUTH_ISSUER` | `STORY_GAME_KEYCLOAK_ISSUER` | wie bisher |
| `STORY_GAME_AUTH_AUDIENCE` | `STORY_GAME_KEYCLOAK_AUDIENCE` | wie bisher |
| `STORY_GAME_AUTH_JWKS_URI` | `STORY_GAME_KEYCLOAK_JWKS_URI` | aus dem Profil |
| `VITE_AUTH_AUTHORITY` | `VITE_KEYCLOAK_URL`, `VITE_KEYCLOAK_REALM` | `http://auth.storygame.localhost/realms/story-game` |
| `VITE_AUTH_CLIENT_ID` | `VITE_KEYCLOAK_CLIENT_ID` | wie bisher |

- Ist eine alte Backend-Variable noch gesetzt, bricht der Start ab und nennt
  den neuen Namen. Sonst gälte still die Vorgabe und jede Anfrage endete mit
  401.
- Eine leere Audience schaltet die Prüfung ab. So steht es in der Doku; heute
  lehnt der Prüfer dann jedes Token ab, weil der leere Text nicht zu `None`
  wird.
- Die Variablen des Keycloak-Containers (`KEYCLOAK_DB`, `KEYCLOAK_HOST_PORT`
  usw.) bleiben. Sie gehören zu Keycloak selbst.

## Neuer Endpunkt

`GET /api/v1/session`, mit gültigem Token, sonst 401. Antwort:
`{"username": string | null, "is_admin": boolean}`. Die Rolle bestimmt weiter
allein das Backend; die Antwort steuert nur, was die Oberfläche zeigt.

## Frontend

- `oidc-client-ts` ersetzt `keycloak-js` (Version 3.5.0 am 2026-12-30,
  Apache-2.0). Nur `src/api/auth.ts` und die Rückkehrseite der stillen
  Anmeldung kennen die Bibliothek.
- Die exportierten Funktionen (`checkSession`, `ensureAuth`, `login`, `logout`,
  `currentUsername`, `isAdmin`) behalten Namen und Signatur; Komponenten
  ändern sich nicht.

| Verhalten | Umsetzung |
|---|---|
| Prüfung ohne Weiterleitung | stille Anmeldung im iframe; `login_required` heißt „nicht angemeldet“, andere Fehler bleiben Fehler |
| Rückkehrseite des iframe | eigener kleiner Vite-Einstieg mit der Bibliothek statt `silent-check-sso.html` |
| Anmeldung | Rückkehr auf den festen Pfad `/auth/callback`; die vorherige Seite steht im `state` und wird danach geöffnet, nur innerhalb der eigenen Adresse |
| Token-Ablage | nur im Arbeitsspeicher, wie heute; die Vorgabe der Bibliothek (`sessionStorage`) wird überschrieben |
| Erneuern | automatisch; schlägt es fehl, geht es zur Anmeldung |
| Abmelden | beim Anbieter, Rückkehr zur Startseite |

- Der feste Rückkehrpfad ist nötig, weil manche Anbieter nur genau
  eingetragene Adressen erlauben. Das Keycloak-Realm erlaubt ihn schon
  (`/*`).
- Nach erfolgreicher Anmeldung lädt `auth.ts` einmal `/api/v1/session`, bevor
  `checkSession` fertig ist. So bleiben `isAdmin` und `currentUsername`
  synchron.
- Scheitert dieser Abruf, gilt der Nutzer als angemeldet, aber ohne Namen und
  Admin-Recht. Der nächste Aufruf versucht es erneut; der Fehlschlag wird
  nicht gemerkt.

## Randbedingungen

- Der Issuer-Wert bleibt zeichengenau gleich. Er ist Teil des Schlüssels in
  `game_run_members`; ein anderer Wert trennt Nutzer von ihren Spielen.
- Datenbank, Spielregeln, Realm-Datei und Nginx ändern sich nicht.
- Backend und Frontend werden gemeinsam ausgeliefert, weil das Frontend den
  neuen Endpunkt braucht.
- Keine Regeländerung nötig. Die neuen Dateien kommen in
  `Backend/tests/architecture/test_scopes.py` in die Liste ohne Scope.

## Bewusste Abweichung

`keycloak-js` beobachtet, ob die Sitzung in einem anderen Tab endet.
`oidc-client-ts` tut das in der Vorgabe nicht. Ein zweiter Tab arbeitet dann
bis zum nächsten Erneuern des Tokens weiter (Laufzeit im Realm: 1 Stunde).
Vorschlag: so lassen.

## Tests

- Die Fälle aus `test_token_verifier.py` laufen gegen
  `OidcTokenVerifier` mit `KEYCLOAK` weiter und sichern das Verhalten. Dazu
  kommen ein erfundenes zweites Profil, die leere Audience, der unbekannte
  Anbieter und die alten Variablen.
- `/api/v1/session`: ohne Token, Spieler, Admin.
- Zehn weitere Testdateien in `Backend/tests/api` bauen den Prüfer selbst.
  Sie nutzen künftig einen gemeinsamen Helfer.
- `auth.test.ts`: jede Zeile der Tabelle oben, dazu der gescheiterte Abruf der
  Sitzung und ein fremdes Rückkehrziel.
- Ein Architekturtest hält fest, dass `keycloak` im Backend-Quelltext nur in
  `infrastructure/auth/` und `api/config.py` vorkommt.
- Von Hand mit echtem Keycloak: Kriterium 6.

## Risiken

- Die stille Anmeldung hängt an Cookies des Anbieters im iframe. Liegen
  Anwendung und Anbieter später auf fremden Domains, können Browser das
  blockieren; die Nutzer müssten sich nach dem Neuladen neu anmelden. Lokal
  ist es zu prüfen, vor einem Hosting erneut.
- Das Profil ist nur gegen Keycloak wirklich erprobt. Der zweite Anbieter kann
  kleine Ergänzungen brauchen.

## Betroffene Dateien

- Backend: `api/auth/` (entfällt), `api/dependencies.py`, `api/config.py`,
  `api/app.py`, neuer Router und Schema für die Sitzung, Kommentare in
  `domain/game_run.py`, `api/routers/diagnostics.py`,
  `api/default_configuration.py`
- Frontend: `src/api/auth.ts`, `src/api/client.ts`, `src/vite-env.d.ts`,
  `src/routes/routes.tsx` (Rückkehrpfad), `vite.config.ts`, `package.json`,
  `public/silent-check-sso.html` (entfällt)
- Betrieb: `compose.yaml`, `Backend/.env.example`
- Docs: `http-api.md`, `catalog-api.md`, `catalog-infrastructure.md`,
  `catalog-frontend.md`, Techdocs (Architektur, Konfiguration, Schnittstellen,
  `operations/keycloak.md`), beide READMEs
