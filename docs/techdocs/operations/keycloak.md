# Lokales Keycloak

Keycloak läuft als eigener Compose-Service (`keycloak`) mit einem beim Start
importierten Realm (`configs/keycloak/story-game-realm.json`) — kein
manuelles Einrichten über die Keycloak-Admin-Konsole nötig. Erreichbar ist
es, wie Frontend und Backend auch, über den nginx-Proxy
(`auth.storygame.localhost`).

## Starten

```bash
./story-starter start
```

oder gezielt nur dieser Service:

```bash
docker compose up keycloak
```

Keycloaks Datenbestand (Realm, Nutzer, Sessions) liegt in einer eigenen,
persistenten Postgres-Instanz (Service `keycloak-postgres`, Volume
`story-game-keycloak-db-data`) — analog zur `postgres`-DB der Story-Engine.
Der Realm-Import (`start-dev --import-realm`) läuft zwar bei jedem Start,
überspringt einen bereits existierenden Realm aber und überschreibt ihn
nicht. Das Volume bleibt über `docker compose down` hinweg erhalten und wird
nur bei Bedarf gelöscht (siehe "Zurücksetzen" unten).

Die beiden Test-User (`player-one`/`player-two`, siehe unten) haben in der
Realm-Datei eine fest eingetragene `id` — damit bleibt ihr Keycloak-Nutzer,
und damit der `sub`-Claim in ihren Tokens, über Neustarts und Re-Importe
hinweg stabil. Ohne feste `id` vergibt Keycloak bei jedem Neu-Import eine
neue zufällige UUID, wodurch alle unter der alten Identität gespeicherten
GameRuns für den Nutzer unzugreifbar würden ("Die aufrufende Identität
gehört nicht zu diesem GameRun").

Lokale Änderungen über die Admin-Konsole, die nicht in der Realm-Datei
stehen, werden von einem erneuten Import ohnehin nicht berührt (da der
Import einen existierenden Realm überspringt) — für dauerhafte Anpassungen
trotzdem die Realm-Datei bearbeiten, damit sie auch nach einem
"Zurücksetzen" (siehe unten) wieder vorhanden sind.

### Zurücksetzen

Um Keycloak wirklich wieder aus der Realm-Datei neu aufsetzen zu lassen
(z. B. um eine Änderung an bereits importierten Nutzern zu erzwingen, oder
um einen kaputten lokalen Zustand loszuwerden):

```bash
./story-starter reset-auth
```

Der Befehl entfernt die Keycloak-Container und deren Datenbank-Volume und
startet den Stack neu. Manuell entspricht das:

```bash
docker compose down keycloak keycloak-postgres
docker volume rm story-game_story-game-keycloak-db-data
docker compose up keycloak
```

Das löscht den kompletten Keycloak-Datenbestand unwiederbringlich (Realm,
Nutzer, Sessions) — nicht die Story-Engine-Datenbank. **Nur für reine
Testumgebungen:** Selbst angelegte Nutzer bekommen beim erneuten Anlegen eine
neue Identität und kommen nicht mehr an ihre Spiele.

- Admin-Konsole: `http://localhost:${KEYCLOAK_HOST_PORT:-8082}` (Login
  `admin`/`admin`, siehe `KEYCLOAK_ADMIN`/`KEYCLOAK_ADMIN_PASSWORD` in
  `compose.yaml`) — direkt über den veröffentlichten Container-Port, nicht
  über nginx.
- Login-/Token-Endpunkte für die Anwendung: `http://auth.storygame.localhost`
  (über nginx, siehe `configs/nginx/storygame.conf`).
- Realm: `story-game`
- Client (für das Backend): `story-game-backend`, vertraulicher Client mit
  Secret und PKCE. Das Secret in der Realm-Datei ist nur für die lokale
  Entwicklung; sonst ein eigenes in Keycloak erzeugen und als
  `STORY_GAME_AUTH_CLIENT_SECRET` setzen.

## Bestehendes Realm umstellen

Ein bereits importiertes Realm bekommt den Client `story-game-backend` nicht von
selbst. Ihn einmalig in der Admin-Konsole im Realm `story-game` anlegen. Gibt es
ihn schon mit der früheren Rückkehradresse `http://backend.storygame.localhost/…`,
reicht Schritt 3; sonst meldet Keycloak *Invalid parameter: redirect_uri*.

1. *Clients → Create client*: Typ *OpenID Connect*, Client ID
   `story-game-backend`.
2. *Client authentication* einschalten; bei *Authentication flow* nur *Standard
   flow* lassen.
3. *Valid redirect URIs*: `http://storygame.localhost/api/v1/auth/callback`
   (für ein Backend ohne Docker auch `http://localhost:8000/api/v1/auth/callback`).
   *Valid post logout redirect URIs*: `http://storygame.localhost/` (ohne Docker
   auch `http://localhost:5173/`).
4. *Client → Advanced → Advanced settings*: *Proof Key for Code Exchange Code
   Challenge Method* auf `S256`.
5. *Client → Client scopes → story-game-backend-dedicated → Add mapper → By
   configuration → User Realm Role*: Name `realm-roles-in-id-token`, *Token Claim
   Name* `realm_access.roles`, *Multivalued* und *Add to ID token* ein. Ohne
   diesen Mapper hat niemand die Rolle `admin`.
6. *Client → Credentials*: Das Secret kopieren und beim Start als
   `STORY_GAME_AUTH_CLIENT_SECRET` setzen (oder dort das Secret aus der
   Realm-Datei eintragen).

Der alte Client `story-game-frontend` wird nicht mehr gebraucht und kann danach
gelöscht werden. Nutzer und Spiele bleiben erhalten.

## Test-Logins

Das importierte Realm enthält zwei Spielernutzer, extra für den Fall
"mehrere Spieler parallel" — zwei Browserfenster (oder eines im
Inkognito-Modus), zwei Logins, zwei unabhängige Spielstände, sowie `TestAdmin` mit der Rolle `admin`
(siehe unten):

| Benutzername | Passwort |
| --- | --- |
| `player-one` | `player-one` |
| `player-two` | `player-two` |
| `TestAdmin` | `TestAdmin` (Rolle `admin`) |
| `admin` | `admin` (Rolle `admin`) |

## Rolle `admin`

Die Einstellungen der Anwendung (Prompts, Modellwahl, Welt-Tracking) dürfen nur
Nutzer mit der Realm-Rolle `admin` ändern. Das Backend liest die Rolle aus
dem Claim `realm_access.roles` des ID-Tokens bei der Anmeldung und antwortet ohne
sie mit HTTP 403; das Frontend blendet den Menüpunkt nur zusätzlich aus. Eine neue
oder entzogene Rolle wirkt ab der nächsten Anmeldung.

- Das importierte Realm enthält die Rolle und die Test-Nutzer `TestAdmin`
  (Passwort `TestAdmin`) und `admin` (Passwort `admin`), die sie tragen. Keycloak speichert Benutzernamen
  kleingeschrieben (`testadmin`); die Anmeldung ignoriert die Schreibweise.
- Ein bereits importiertes Realm wird nicht erneut importiert. Dort die Rolle
  einmalig in der Admin-Konsole anlegen (*Realm roles → Create role*, Name
  `admin`) und dem eigenen Nutzer zuweisen (*Users → Role mapping*), oder das
  Realm wie unter "Zurücksetzen" neu aufsetzen.

## Die API mit `curl` aufrufen

Die API nimmt nur das Sitzungs-Cookie an, keine Tokens. Im Browser anmelden, in
den Entwicklerwerkzeugen unter *Cookies* für `storygame.localhost` den
Wert von `story_game_session` kopieren und mitschicken:

```bash
curl -H "Cookie: story_game_session=<wert>" http://storygame.localhost/api/v1/runs
```

Schreibende Aufrufe brauchen zusätzlich `-H "Origin: http://storygame.localhost"`.
Der Wert ist so vertraulich wie ein Passwort; Abmelden macht ihn wertlos.

## Warum es zwei Adressen für Keycloak gibt

Das Backend läuft im `backend`-Container, der Browser auf dem Host. Der Browser
erreicht Keycloak über nginx (`http://auth.storygame.localhost/...`). Diese
Adresse steht als `iss` im ID-Token, und das Backend vergleicht sie mit
`STORY_GAME_AUTH_ISSUER`. Code eintauschen und Signaturschlüssel holen macht das
Backend selbst, direkt über den Compose-Servicenamen (`http://keycloak:8080/...`)
aus `STORY_GAME_AUTH_INTERNAL_URL`. Siehe `compose.yaml` und
[HTTP-API](../../development/interfaces/http-api.md).

## Typische Probleme

- **`backend`-Service startet nicht / hängt bei "waiting for keycloak"**: den
  Healthcheck-Status prüfen (`docker compose ps`), Logs mit
  `docker compose logs keycloak` ansehen. Keycloaks Start (inkl. Realm-Import)
  dauert im Dev-Modus einige Sekunden.
- **„Client not found“ oder „Invalid parameter: redirect_uri“ bei Keycloak**: Der
  Client fehlt im Realm oder hat eine andere Rückkehradresse. Sie muss
  `STORY_GAME_PUBLIC_URL` plus `/api/v1/auth/callback` sein (siehe
  [Bestehendes Realm umstellen](#bestehendes-realm-umstellen)).
- **„Die Anmeldung hat nicht geklappt“**: Der Grund steht als `login_failed` im
  Log des Backends (`docker compose logs backend`). `unauthorized_client` oder
  `invalid_client` heißt: falsches `STORY_GAME_AUTH_CLIENT_SECRET`. „anderer
  Issuer“ heißt: `STORY_GAME_AUTH_ISSUER` ist nicht genau die Adresse, unter der
  der Browser Keycloak erreicht (Schreibweise, Schrägstrich am Ende, Port).
- **Angemeldet, aber ohne Einstellungen**: Dem Client fehlt der Rollen-Mapper,
  oder die Rolle wurde erst nach der Anmeldung vergeben; ab- und neu anmelden.
- **„Die Anmeldung hat geklappt, aber dein Browser schickt sie nicht mit“**: Der
  Browser hält das Sitzungs-Cookie zurück. Cookies für die Seite erlauben, sie
  über `http://storygame.localhost/` öffnen und prüfen, dass `VITE_API_BASE_URL`
  und `STORY_GAME_PUBLIC_URL` dieselbe Adresse haben.
- **`auth.storygame.localhost` wird nicht aufgelöst**: die meisten modernen
  Betriebssysteme lösen `*.localhost` automatisch auf `127.0.0.1` auf; falls
  nicht, einen Eintrag in `/etc/hosts` ergänzen (analog zu
  `storygame.localhost`/`backend.storygame.localhost`, falls die dort schon
  funktionieren).
